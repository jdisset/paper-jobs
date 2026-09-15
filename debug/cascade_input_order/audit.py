#!/usr/bin/env python
"""Cascade (Lc) input-ordering audit.

Verifies, end to end, that the Cascade family uses the correct per-network input
order across: recipe -> built network -> raw parquet columns -> X/Y eval contract
-> prediction support -> model prediction. Then runs a SCRAMBLE CONTROL: re-predicts
each recipe with permuted input columns and checks that the correct (network) order
is the best-fitting permutation. If a "bad" recipe fits BETTER under some scramble,
the pipeline is feeding mis-ordered columns. If the correct order is always best (or
ties for 1-input nets), ordering is sound and bad predictions are genuine model error.

Run:  python paper-jobs/debug/cascade_input_order/audit.py [--part A|B|all] [--full]
Writes: report.md, audit.json in this dir.
"""

import itertools
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PJ = HERE.parents[1]
PAGES = PJ / "SI" / "topology_tables" / "pages"
MODELS = PJ / "models" / "generalization"

GRID_METRICS = {
    "hypercube_res": 64,
    "hypercube_min": 0.0,
    "hypercube_max": 0.7,
    "radius": 0.1,
    "sigma_in_radius": 3.0,
    "min_points": 20,
    "k": 256,
    "subsample_n": 64000,
    "subsample_knn_k": 64,
    "subsample_density_quantile": 0.025,
}


def load_pages():
    import yaml

    entries = []
    for p in sorted(PAGES.glob("Lc_p*.yaml")):
        rows = yaml.safe_load(p.read_text())
        for r in rows:
            entries.append((r["network_name"], r["datafile_path"]))
    return entries


def dbsource(entries):
    from biocomptools.toollib.datasources import DBSource

    return DBSource(content=[{"network_name": n, "datafile_path": f} for n, f in entries])


def structural_audit():
    """Part A: recipe/network/parquet/eval-contract ordering audit."""
    import pandas as pd
    from biocomp.utils import escape
    from biocomp.datautils import get_network_XY, network_data_check

    entries = load_pages()
    print(f"[A] {len(entries)} Lc recipes from {len(list(PAGES.glob('Lc_p*.yaml')))} pages\n")
    src = dbsource(entries)
    rows = []
    for net, datafile in src.networks_and_datafiles:
        rec = {"network": net.name, "datafile": datafile.file}
        try:
            net.build(src._lib)
            bn = net.network
            out_proteins = bn.get_output_proteins()
            inv_in = bn.get_inverted_input_proteins()
            in_pos = bn.get_inverted_input_positions()  # input idx -> output idx
            rec["nb_inputs"] = bn.nb_inputs
            rec["nb_outputs"] = bn.nb_outputs
            rec["output_proteins"] = out_proteins
            rec["input_proteins_network_order"] = inv_in
            rec["input_pos_to_output_pos"] = {int(k): int(v) for k, v in in_pos.items()}

            # recipe input_axes (if any)
            rc = getattr(getattr(net, "recipe", None), "content", None)
            axes = None
            if isinstance(rc, dict):
                axes = rc.get("input_axes") or rc.get("input_order")
            rec["recipe_input_axes"] = axes

            # parquet columns
            dpath = Path(src.path_prefix / datafile.file).expanduser().resolve()
            df = pd.read_parquet(dpath)
            cols = list(df.columns)
            rec["parquet_columns"] = cols

            # name-anchored join check: every escaped output protein present as a column?
            esc_out = escape(out_proteins)
            missing = [p for p in esc_out if p not in set(cols)]
            rec["escaped_output_proteins"] = esc_out
            rec["missing_columns"] = missing

            # load X, Y in network order, run the framework's own contract check
            X, Y = get_network_XY(bn, dpath)
            rec["X_shape"] = list(X.shape)
            rec["Y_shape"] = list(Y.shape)
            network_data_check(X, Y, bn)  # asserts X[:,i] nan-aligned to Y[:,mapping[i]]

            # explicit value-identity check: X col i must equal Y col mapping[i]
            value_ok = True
            for ipos, opos in in_pos.items():
                m = ~np.isnan(X[:, ipos]) & ~np.isnan(Y[:, opos])
                if not np.allclose(X[m, ipos], Y[m, opos]):
                    value_ok = False
                    break
            rec["X_eq_Y_at_mapping"] = value_ok

            # independent name-based reconstruction: pull escaped input-protein cols
            # straight from the parquet and compare to framework X, column by column.
            esc_in = escape(inv_in)
            recon = df[esc_in].to_numpy()
            # row order may differ only if framework drops rows; shapes should match
            recon_ok = recon.shape == X.shape and np.allclose(
                np.nan_to_num(recon), np.nan_to_num(X)
            )
            rec["independent_namejoin_matches_X"] = bool(recon_ok)

            rec["status"] = "OK" if (not missing and value_ok and recon_ok) else "CHECK"
        except Exception as e:
            import traceback

            rec["status"] = "ERROR"
            rec["error"] = f"{type(e).__name__}: {e}"
            rec["traceback"] = traceback.format_exc().splitlines()[-4:]
        rows.append(rec)
        flag = {"OK": "  ok", "CHECK": "??", "ERROR": "ERR"}.get(rec["status"], "?")
        print(
            f"  [{flag}] {rec['network'][:60]:60s} "
            f"in={rec.get('nb_inputs','?')} order={rec.get('input_proteins_network_order')}"
        )
        if rec["status"] != "OK":
            print(f"        -> {rec.get('error') or rec}")
    return rows


def _predict_on(model, network_pd, x, cap=400000):
    """Mirror build_support_prediction but take a RAW x array (so we can feed permuted
    columns). predict_at is consumed in NETWORK order; input_order stays None."""
    from biocomptools.modelmodel import network_model_for
    from biocomptools.toollib.networkprediction import NetworkPrediction

    built = network_pd.metadata["built_network"]
    x = np.asarray(x, dtype=np.float32)
    if cap and x.shape[0] > cap:
        idx = np.sort(np.random.default_rng(0).choice(x.shape[0], size=cap, replace=False))
        x = x[idx]
    pred = NetworkPrediction(
        predict_at=[x],
        per_prediction_info=[network_pd.metadata],
        network_model=network_model_for(model, [built]),
        input_order=None,
        max_evals=400000,
        device="cpu",
        enable_gridstats=False,
    )
    return pred.get_data_lazy()[0]


def prediction_scramble(full=False):
    """Part B: per-recipe gRMSE for held-out (SMLblLbrN) + full (SMLcLblLbrN) models,
    plus a column-permutation control to confirm network order is the best fit."""
    from biocomptools.modelmodel import BiocompModel
    from biocomptools.jeanplot_panels.pipelines import aggregate_runs, model_grmse_for

    held = BiocompModel.load(MODELS / "SMLblLbrN.bestmodel.pickle")
    fullm = BiocompModel.load(MODELS / "SMLcLblLbrN.bestmodel.pickle")
    print("\n[B] held-out model = SMLblLbrN, full model = SMLcLblLbrN\n")

    entries = load_pages()
    if not full:
        entries = entries[:8]  # quick pass; --full does all
    src = dbsource(entries)
    D = src.get_data()  # list[PlotData], network order
    rows = []
    for pd_i in D:
        name = pd_i.metadata.get("network_name", "?")
        bn = pd_i.metadata.get("built_network")
        inv_in = bn.get_inverted_input_proteins()
        nin = bn.nb_inputs
        support = aggregate_runs([pd_i])
        sx0 = np.asarray(support.x)
        rec = {"network": name, "nb_inputs": nin, "input_order": inv_in}

        # correct-order gRMSE for both models
        for tag, model in (("held", held), ("full", fullm)):
            pred = _predict_on(model, pd_i, sx0)
            g = model_grmse_for(pred, [pd_i], GRID_METRICS, rescaler=model.rescaler)
            rec[f"grmse_{tag}"] = g["mean"]

        # SCRAMBLE CONTROL: re-predict with every input permutation, compare gRMSE to the
        # correct (identity) order — for BOTH the held-out and the well-fitting full model
        # (full is the sensitive discriminator: if its good fit survives only the correct
        # order, identity must be decisively best). Also order SENSITIVITY: how much yhat
        # changes under a swap (0 => model ignores order => any bug would be invisible).
        if nin >= 2:
            for mtag, model in (("held", held), ("full", fullm)):
                scr = {}
                yhat_id = None
                sens = 0.0
                for perm in itertools.permutations(range(nin)):
                    tag = "identity" if perm == tuple(range(nin)) else "".join(map(str, perm))
                    pred = _predict_on(model, pd_i, sx0[:, list(perm)])
                    g = model_grmse_for(pred, [pd_i], GRID_METRICS, rescaler=model.rescaler)
                    scr[tag] = g["mean"]
                    yv = np.asarray(pred.y, dtype=np.float64)
                    if tag == "identity":
                        yhat_id = yv
                    elif yhat_id is not None and yv.shape == yhat_id.shape:
                        sens = max(sens, float(np.nanmean(np.abs(yv - yhat_id))))
                rec[f"scramble_grmse_{mtag}"] = scr
                rec[f"order_sensitivity_{mtag}"] = sens
                finite = {k: v for k, v in scr.items() if v is not None and v == v}
                if finite:
                    best = min(finite, key=finite.get)
                    rec[f"best_perm_{mtag}"] = best
                    rec[f"identity_is_best_{mtag}"] = best == "identity"
                    rec[f"identity_minus_best_{mtag}"] = round(
                        scr.get("identity", float("nan")) - finite[best], 5
                    )
        rows.append(rec)
        gh = rec["grmse_held"]
        gf = rec["grmse_full"]
        print(
            f"  {name[:50]:50s} in={nin} "
            f"held={gh if gh is None else round(gh,4)!s:>7} "
            f"full={gf if gf is None else round(gf,4)!s:>7} "
            + (
                f"full:best={rec.get('best_perm_full')} dId={rec.get('identity_minus_best_full')} sens={rec.get('order_sensitivity_full',0):.3g}"
                if nin >= 2
                else "(1-input)"
            )
        )
    return rows


def main(argv):
    part = "all"
    full = False
    for a in argv:
        if a.startswith("--part"):
            part = a.split("=")[-1] if "=" in a else "all"
        if a == "--full":
            full = True
    if argv and argv[0] in ("A", "B", "all"):
        part = argv[0]

    if part in ("A", "all"):
        s = structural_audit()
        (HERE / "audit_A.json").write_text(json.dumps({"structural": s}, indent=2, default=str))
    if part in ("B", "all"):
        p = prediction_scramble(full=full)
        (HERE / "audit_B.json").write_text(json.dumps({"prediction": p}, indent=2, default=str))
    print(f"\nwrote per-part JSON to {HERE}")


if __name__ == "__main__":
    main(sys.argv[1:])
