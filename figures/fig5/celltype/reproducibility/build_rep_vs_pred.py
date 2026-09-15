#!/usr/bin/env python3
"""Data builder for the rep_gRMSE vs pred_gRMSE scatter (rep_vs_pred.yaml).

Runs the heavy, gate-INDEPENDENT pass once and writes two CSVs that the jeanplot job reads:
  out/rep_vs_pred_pairs.csv   per within-line repeat PAIR: circ, line, cls, short, exp_a,
                              exp_b, gap_days, rep_grmse  (gap_days is what the time gate filters)
  out/rep_vs_pred_points.csv  per (circuit, line): + atom, heldout_model, pred_grmse, n_pairs

One point per (circuit, cell line) that has within-line repeats:
  rep_grmse  — data-vs-data surface gRMSE between repeat measurements of that circuit IN THAT
               LINE (the experimental reproducibility floor).
  pred_grmse — LEAVE-ARCH-CLASS-OUT model prediction gRMSE for that circuit (held out on its
               topology atom; ARPE-19/CHO are additionally zero-shot on the line). Gate-INDEPENDENT.
Both on the SAME latent surface-gRMSE ruler (the dataset_table gRMSE pill metric). The gate
(rep_vs_pred.yaml's max_gap_days) only filters which pairs count toward rep_grmse, so it is a
cheap knob on the CSV — no recompute needed.

Replicate sources (ALL of them, not just the 12 cross-line kernel):
  HEK     every group in data/replicates/groups_metadata.yaml with >=2 HEK experiments
  ARPE-19 2026-05-25 (b1) + 2026-06-04 v2 base/-2  (repro/all.yaml)
  CHO     2026-05-25 only -> NO within-line repeat exists (single batch); reported, not built.

  BIOCOMP_SQLITE_DB_PATH=.../biocomp_celltype.sqlite python build_rep_vs_pred.py
"""

import csv
import os
import re
from collections import defaultdict
from datetime import date
from itertools import combinations
from pathlib import Path
from statistics import median

import numpy as np
import yaml

PJ = Path(__file__).resolve().parents[4]
os.environ.setdefault(
    "BIOCOMP_SQLITE_DB_PATH", str(PJ / "out/celltype_repro/biocomp_celltype.sqlite")
)
OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)
MODEL = str(PJ / "models/generalization/SMLcLblLbrN.bestmodel.pickle")

GRID_METRICS = dict(
    hypercube_res=64,
    hypercube_min=0.0,
    hypercube_max=0.7,
    radius=0.1,
    sigma_in_radius=3.0,
    min_points=20,
    k=256,
    subsample_n=64000,
    subsample_knn_k=64,
    subsample_density_quantile=0.025,
)

from biocomptools.jeanplot_panels.pipelines import load_paper_dataset, load_replicate_runs  # noqa: E402
from biocomptools.modelmodel import BiocompModel, NetworkModel  # noqa: E402
from biocomptools.toollib.networkprediction import NetworkPrediction  # noqa: E402
from biocomptools.toollib.kernel_floor import lattice_grid_rmse  # noqa: E402

DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
NONHEK = ("ARPE", "CHO", "iPS")


def is_hek(xp: str) -> bool:
    return not any(t in xp for t in NONHEK)


def date_of(name: str):
    m = DATE_RE.match(name)
    return date(*map(int, m.groups())) if m else None


def classify(circ: str, short: str) -> str:
    """architecture class for colouring — derived from the descriptive group name / circuit stem."""
    s = f"{short} {circ}".lower()
    # stem prefixes may live on either field: cross-line groups key `circ` by group id, so the
    # architecture stem is only in `short`.
    stems = (circ, short)
    if "cascade" in s:
        return "cascade"
    if "triple" in s or any(x.startswith("3R") for x in stems):
        return "triple region"
    if "dual" in s or any(x.startswith("DR") for x in stems):
        return "dual region"
    if "bandpass" in s or any(x.startswith("BP") for x in stems):
        return "bandpass"
    if "highpass" in s:
        return "highpass"
    if "lowpass" in s:
        return "lowpass"
    if "single" in s or any(re.search(r"(out_1_1|_Y)$", x) for x in stems):
        return "single ERN"
    return "other"


# ---- collect every measured surface (HEK all groups + ARPE/CHO 2026 panel) --------------------
# each surface: dict(circ, line, exp, gap-date, n_inputs, proteins, pd, class)
surfaces: list[dict] = []


def add_surface(pd_, circ, line, exp, short, bn):
    net = pd_.metadata["built_network"]
    surfaces.append(
        dict(
            circ=circ,
            line=line,
            exp=exp,
            day=date_of(exp),
            short=short,
            bn=bn,
            n_inputs=int(net.nb_inputs),
            proteins=tuple(net.get_inverted_input_proteins()),
            pd=pd_,
            cls=classify(circ, short),
        )
    )


print("loading 2026 panel (ARPE-19 v1/v2 + CHO) ...")
for d in load_paper_dataset(str(PJ / "data/cell_types/repro/all.yaml")):
    nm, fs = d.metadata["network_name"], d.metadata["file_stem"]
    if is_hek(nm):
        continue  # HEK comes from the replicate-group catalog (covers all groups, not just kernel)
    circ = re.sub(r"-2$", "", fs)
    if nm.startswith("2026-05-25_ARPE19"):
        line, exp = "ARPE19", "2026-05-25_ARPE19"
    elif nm.startswith("2026-06-04_ARPE19v2"):
        line, exp = (
            "ARPE19",
            ("2026-06-04_ARPE19v2-2" if fs.endswith("-2") else "2026-06-04_ARPE19v2"),
        )
    elif nm.startswith("2026-05-25_CHO"):
        line, exp = "CHO", "2026-05-25_CHO"
    else:
        continue
    add_surface(d, circ, line, exp, circ, circ)

print("loading ALL HEK replicate-group runs ...")
groups = yaml.safe_load((PJ / "data/replicates/groups_metadata.yaml").read_text())["groups"]

# The HEK bio catalog is generated from the training corpus, so it misses HEK runs that only the
# cross-line catalog knows (the 2026-07-29 gap-matched arm). Fold those in, attached to the bio
# group sharing a recipe so they pair with its existing runs; a kernel circuit with no bio group
# becomes its own group (its canonical + 2026 runs are then a genuine HEK pair).
xline = yaml.safe_load((PJ / "data/cell_types/repro/crossline_groups.yaml").read_text())["groups"]
known = {r["recipe_name"] for g in groups.values() for r in g.get("runs") or []}
for xgid, xg in xline.items():
    hek_runs = [r for r in xg.get("runs") or [] if is_hek(r.get("xp", ""))]
    extra = [r for r in hek_runs if r["recipe_name"] not in known]
    if not extra:
        continue
    sibs = {r["recipe_name"] for r in hek_runs}
    gid = next(
        (g for g, gg in groups.items() if {r["recipe_name"] for r in gg.get("runs") or []} & sibs),
        None,
    )
    if gid is None:
        groups[xgid] = {"short_name": xg.get("short_name", xgid), "runs": hek_runs}
        print(f"  [+group] {xgid}: {len(hek_runs)} HEK runs (no bio group)")
    else:
        groups[gid]["runs"] = (groups[gid].get("runs") or []) + extra
        print(f"  [+runs]  {gid}: +{len(extra)} from {xgid}")

for gid, grp in groups.items():
    short = grp.get("short_name", gid)
    for run in grp.get("runs", []) or []:
        if not is_hek(run.get("xp", "")):
            continue
        try:
            ds = load_replicate_runs([run])
        except Exception as e:
            print(f"  [skip] {run.get('recipe_name')}: {str(e)[:60]}")
            continue
        if ds:
            # circuit == the replicate GROUP (structural fingerprint); runs may carry different
            # basenames across experiments, so keying on basename would split a group into
            # singletons and form no within-line pairs.
            bn = re.sub(r"-r?2$", "", run.get("raw_basename", "") or "")
            add_surface(ds[0], gid, "HEK", run["xp"], short, bn)

print(f"  {len(surfaces)} surfaces total")


# ---- one model pass over every surface --------------------------------------------------------
# X can carry padded extra columns (force_single_output: X.shape[1] > nb_inputs); the first
# nb_inputs columns are the real inputs (eval contract), the rest is padded Y -> trim. Y can carry
# a 2nd reporter output -> keep the main (first) output.
def trim_x(x, ni):
    x = np.asarray(x, dtype=np.float32)
    return x[:, :ni] if (x.ndim > 1 and x.shape[1] != ni) else x


def native_x(s):
    return trim_x(s["pd"].x, s["n_inputs"])


def main_y(arr):
    arr = np.asarray(arr, dtype=np.float32)
    return arr[:, :1] if (arr.ndim > 1 and arr.shape[1] > 1) else arr


# index surfaces by circuit
by_circ: dict[str, list[int]] = defaultdict(list)
for i, s in enumerate(surfaces):
    by_circ[s["circ"]].append(i)

# ---- per-circuit architecture atom -> leave-that-class-out model -------------------------------
# generalization atoms: S=single M=multi-1layer Lc=cascade Lbl=bandpass-TRBL Lbr=bandpass-TLBR N=no-seq.
# dual-region / triple-region / generic bandpass are NOT atoms, so the full model never trained on
# them -> the full model IS already their leave-class-out. Held-out model = all atoms minus the
# circuit's atom; OOD architectures -> full model. ONE fixed ruler (full-model rescaler) for every
# gRMSE so x and y are comparable across points; only the PREDICTION uses the per-circuit model.
ALL_ATOMS = ["S", "M", "Lc", "Lbl", "Lbr", "N"]
FULL = "".join(ALL_ATOMS)  # SMLcLblLbrN
ATOM_SELECTORS = {
    "S": "single_ern.yaml",
    "M": "multi_ern_1layer.yaml",
    "Lc": "fine_cascade.yaml",
    "Lbl": "fine_bandpass_TRBL.yaml",
    "Lbr": "fine_bandpass_TLBR.yaml",
    "N": "no_sequestron.yaml",
}


def heldout_model(atom):
    return "".join(a for a in ALL_ATOMS if a != atom) if atom else FULL


print("resolving architecture atoms (training display_name -> atom) ...")
import dracon as dr  # noqa: E402
from biocomptools.toollib.datasources import DBSource  # noqa: E402
from biocomptools.toollib import networkselector as _ns  # noqa: E402

_ctx = {
    k: getattr(_ns, k)
    for k in (
        "NetworkSet",
        "NetworkSetUnion",
        "NetworkSetIntersection",
        "NetworkSetDifference",
        "NetworkSelector",
        "NetworkFilter",
        "CleanupFilter",
        "Regex",
        "iRegex",
    )
}
_loader = dr.DraconLoader(enable_interpolation=True, capture_globals=True, context=_ctx)
TC = PJ / "train/generalization/topology_classes"
atom_by_name: dict[str, str] = {}
for atom, sel in ATOM_SELECTORS.items():
    for net, _df in DBSource(content=_loader.load(str(TC / sel))).networks_and_datafiles:
        atom_by_name[net.display_name] = atom


def fallback_atom(cls, txt):
    if cls in ("single ERN", "highpass", "lowpass"):
        return "S"
    if cls == "cascade":
        return "Lc"
    if cls == "multi":
        return "M"
    if cls == "bandpass":
        if "trbl" in txt:
            return "Lbl"
        if any(t in txt for t in ("tlbr", "bpbltr", "bandpass right", "bandpass_right")):
            return "Lbr"
    return None  # dual / triple / generic bandpass / other -> OOD (full model is already held-out)


circ_atom = {}
for circ, idxs in by_circ.items():
    bns = {surfaces[i]["bn"] for i in idxs}
    hit = next((atom_by_name[b] for b in bns if b in atom_by_name), None)
    s0 = surfaces[idxs[0]]
    circ_atom[circ] = hit or fallback_atom(s0["cls"], f"{s0['short']} {s0['bn']}".lower())
for s in surfaces:
    s["atom"] = circ_atom[s["circ"]]
    s["model_name"] = heldout_model(s["atom"])

# ---- load each needed leave-one-out model; predict per model; ONE ruler = full model ----------
needed = sorted(set(s["model_name"] for s in surfaces) | {FULL})
print(f"loading {len(needed)} models: {needed}")
models = {
    mn: BiocompModel.resolve(path=str(PJ / f"models/generalization/{mn}.bestmodel.pickle"))
    for mn in needed
}
R = models[FULL].rescaler  # fixed gRMSE ruler


def fwd(a):
    return np.asarray(R.fwd(np.asarray(a, dtype=np.float32)), dtype=np.float32)


def aligned_x(s):
    x = np.asarray(s["pd"].x, dtype=np.float32)
    return x[:, np.argsort(s["proteins"])]


def g_data(sa, sb):
    if sorted(sa["proteins"]) != sorted(sb["proteins"]):
        return None
    return float(
        lattice_grid_rmse(
            fwd(aligned_x(sa)),
            fwd(main_y(sa["pd"].y)),
            fwd(aligned_x(sb)),
            fwd(main_y(sb["pd"].y)),
            GRID_METRICS,
        )
    )


print("predicting each surface with its leave-class-out model ...")
pred_data: list = [None] * len(surfaces)
for mn in needed:
    idxs = [i for i, s in enumerate(surfaces) if s["model_name"] == mn]
    if not idxs:
        continue
    m = models[mn]
    pr = NetworkPrediction(
        predict_at=[native_x(surfaces[i]) for i in idxs],
        ground_truth=[main_y(surfaces[i]["pd"].y) for i in idxs],
        per_prediction_info=[surfaces[i]["pd"].metadata for i in idxs],
        network_model=NetworkModel(
            model=m, network=[surfaces[i]["pd"].metadata["built_network"] for i in idxs]
        ),
        device="cpu",
        disable_variational=True,
        enable_gridstats=False,
    )
    pdl = pr.get_data_lazy()
    for j, i in enumerate(idxs):
        pred_data[i] = pdl[j]
print(f"  predicted {sum(p is not None for p in pred_data)}/{len(surfaces)} surfaces")


def g_model(idx):
    pdi = pred_data[idx]
    if pdi is None:
        return None
    s = surfaces[idx]
    return float(
        lattice_grid_rmse(
            fwd(trim_x(pdi.x, s["n_inputs"])),
            fwd(main_y(pdi.y)),
            fwd(native_x(s)),
            fwd(main_y(s["pd"].y)),
            GRID_METRICS,
        )
    )


# ---- within-line repeat pairs (rep_gRMSE) -----------------------------------------------------
print("computing within-line reproducibility (data vs data, no gate) ...")
pair_rows = []  # one per within-line repeat pair (keeps gap for later gating)
rep_by_cl: dict[tuple, list[float]] = defaultdict(list)  # (circ,line) -> [rep gRMSE]
for circ, idxs in by_circ.items():
    for ia, ib in combinations(idxs, 2):
        sa, sb = surfaces[ia], surfaces[ib]
        if sa["line"] != sb["line"]:
            continue  # within-line only (shape == the repeats' line)
        if sa["exp"] == sb["exp"]:
            continue  # same experiment identity is not a repeat
        v = g_data(sa, sb)
        if v is None or not np.isfinite(v):
            continue
        gap = abs((sa["day"] - sb["day"]).days) if (sa["day"] and sb["day"]) else None
        rep_by_cl[(circ, sa["line"])].append(v)
        pair_rows.append(
            dict(
                circ=circ,
                line=sa["line"],
                cls=sa["cls"],
                short=sa["short"],
                exp_a=sa["exp"],
                exp_b=sb["exp"],
                gap_days=gap,
                rep_grmse=v,
            )
        )

# ---- model error per (circuit, line): median over that line's surfaces ------------------------
print("computing model prediction error per (circuit, line) ...")
pred_by_cl: dict[tuple, list[float]] = defaultdict(list)
for i, s in enumerate(surfaces):
    gm = g_model(i)
    if gm is not None and np.isfinite(gm):
        pred_by_cl[(s["circ"], s["line"])].append(gm)

# ---- assemble points --------------------------------------------------------------------------
meta = {s["circ"]: (s["cls"], s["short"], s["atom"], s["model_name"]) for s in surfaces}
points = []
for (circ, line), reps in rep_by_cl.items():
    preds = pred_by_cl.get((circ, line))
    if not preds:
        continue
    cls, short, atom, mname = meta[circ]
    points.append(
        dict(
            circ=circ,
            short=short,
            line=line,
            cls=cls,
            atom=atom or "OOD",
            heldout_model=mname,
            rep_grmse=median(reps),
            pred_grmse=median(preds),
            n_pairs=len(reps),
            max_gap=max(
                (
                    p["gap_days"]
                    for p in pair_rows
                    if p["circ"] == circ and p["line"] == line and p["gap_days"] is not None
                ),
                default=None,
            ),
        )
    )

# per-circuit atom / held-out-model assignment (transparency)
print("\narchitecture atom -> held-out model:")
seen = set()
for circ in sorted(by_circ, key=lambda c: meta[c][1]):
    cls, short, atom, mname = meta[circ]
    if short in seen:
        continue
    seen.add(short)
    print(f"  {short:48.48s} class={cls:13s} atom={str(atom):4s} -> {mname}")

# CHO line coverage report (no within-line repeats expected)
cho_circs = sorted({s["circ"] for s in surfaces if s["line"] == "CHO"})
cho_with_rep = sorted({c for (c, ln) in rep_by_cl if ln == "CHO"})
print(
    f"\nCHO circuits measured: {len(cho_circs)} | with a within-line repeat: {len(cho_with_rep)} "
    f"-> {'none (single batch, expected)' if not cho_with_rep else cho_with_rep}"
)

# ---- write CSVs -------------------------------------------------------------------------------
with (OUT / "rep_vs_pred_pairs.csv").open("w", newline="") as f:
    w = csv.DictWriter(
        f, fieldnames=["circ", "line", "cls", "short", "exp_a", "exp_b", "gap_days", "rep_grmse"]
    )
    w.writeheader()
    w.writerows(pair_rows)
with (OUT / "rep_vs_pred_points.csv").open("w", newline="") as f:
    w = csv.DictWriter(
        f,
        fieldnames=[
            "circ",
            "short",
            "line",
            "cls",
            "atom",
            "heldout_model",
            "rep_grmse",
            "pred_grmse",
            "n_pairs",
            "max_gap",
        ],
    )
    w.writeheader()
    w.writerows(sorted(points, key=lambda p: (p["line"], p["cls"], p["circ"])))

print(f"\n{len(points)} (circuit, line) points  ({len(pair_rows)} within-line pairs, no gate)")
for line in ("HEK", "ARPE19", "CHO"):
    sub = [p for p in points if p["line"] == line]
    print(f"  {line:7s}: {len(sub):2d} points  classes={sorted({p['cls'] for p in sub})}")
print(f"\nwrote {OUT}/rep_vs_pred_pairs.csv + rep_vs_pred_points.csv")
print("render the figure with: jeanplot +figures/fig5/celltype/reproducibility/rep_vs_pred.yaml")
print("DONE_ALLREPS")
