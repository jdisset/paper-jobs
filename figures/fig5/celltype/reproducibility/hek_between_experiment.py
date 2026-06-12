#!/usr/bin/env python3
"""HEK between-experiment reproducibility for the SAME kernel circuits — the HEK analog of
the ARPE-19 between-batch rung, on the same latent gRMSE ruler.

6 of the 12 kernel circuits were measured in 2-5 separate HEK experiments (curated biological
replicate groups, marker-blind fingerprint). We grid each HEK measurement of a circuit and take
the pairwise between-experiment gRMSE. Unlike ARPE-19 v1↔v2 (same calibration, 10 days apart),
these HEK pairs span months-to-years and DIFFERENT calibrations, so this rung bundles biological
+ technical + calibration + protocol drift — an UPPER bound on within-line reproducibility. We
also stratify by the time gap between experiments.

Needs only the model's rescaler (no prediction). Reads the curated groups in
data/replicates/groups_metadata.yaml. Run after repro_analysis.py (writes into the same out/).

  BIOCOMP_SQLITE_DB_PATH=.../biocomp_celltype.sqlite python hek_between_experiment.py
"""

import os
import re
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

PJ = Path(__file__).resolve().parents[4]
os.environ.setdefault(
    "BIOCOMP_SQLITE_DB_PATH", str(PJ / "out/celltype_repro/biocomp_celltype.sqlite")
)
OUT = Path(__file__).parent / "out"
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
NONHEK = ("ARPE", "CHO", "iPS")

from biocomptools.jeanplot_panels.pipelines import load_replicate_runs  # noqa: E402
from biocomptools.modelmodel import BiocompModel  # noqa: E402
from biocomptools.toollib.kernel_floor import lattice_grid_rmse  # noqa: E402

# kernel circuit -> the canonical HEK recipe_name used by data/cell_types/repro/hek.yaml
KERNEL = {
    "CasE_out_1_1": "2024-04-16_CasE_Csy4_Pgu_ratiosp_CasE_out_1_1",
    "Csy4_out_1_1": "2024-04-16_CasE_Csy4_Pgu_ratiosp_Csy4_out_1_1",
    "Pgu_out_1_1": "2024-04-16_CasE_Csy4_Pgu_ratiosp_Pgu_out_1_1",
    "CascadeCasECsy4": "2023-10-01_Cascades_CCv4_CascadeCasECsy4",
    "CascadeCasEPgu": "2023-10-10_Cascades_CCv4_2_CascadeCasEPgu",
    "DRv2_T2": "2023-10-31_ConstraintsV2_4_DRv2_T2",
    "DRBLTRv1_3": "2024-04-09_BPv7_recombCIR_DRBLTRv1_3",
    "3Rv1_1": "2023-11-17_PguConstraints1_BP_DR_3Rv1_1",
    "BPBLTRv1_7": "2024-08-09_BPBRTL_BPBLTRv1_7",
    "BPBLTRv1_10": "2024-08-09_BPBRTL_BPBLTRv1_10",
    "BPv3_3": "2023-11-17_PguConstraints1_BP_DR_BPv3_3",
    "BPv5_1": "2024-02-18_BPv4_BPv5_BPv5_1",
}
COMPLEX = {
    "CascadeCasECsy4",
    "CascadeCasEPgu",
    "DRv2_T2",
    "DRBLTRv1_3",
    "3Rv1_1",
    "BPBLTRv1_7",
    "BPBLTRv1_10",
    "BPv3_3",
    "BPv5_1",
}


def is_hek(xp):
    return not any(t in xp for t in NONHEK)


def days_between(xp_a, xp_b):
    da = re.match(r"(\d{4})-(\d{2})-(\d{2})", xp_a)
    db = re.match(r"(\d{4})-(\d{2})-(\d{2})", xp_b)
    if not (da and db):
        return None
    ya, ma, dda = map(int, da.groups())
    yb, mb, ddb = map(int, db.groups())
    return abs((ya * 365 + ma * 30 + dda) - (yb * 365 + mb * 30 + ddb))


model = BiocompModel.resolve(path=MODEL)
R = model.rescaler
groups = yaml.safe_load((PJ / "data/replicates/groups_metadata.yaml").read_text())["groups"]


def group_for(recipe_name):
    for g in groups.values():
        for run in g.get("runs", []) or []:
            rn = run.get("recipe_name", "")
            if rn and recipe_name.startswith(rn):
                return g
    return None


def fwd(a):
    return np.asarray(R.fwd(np.asarray(a, dtype=np.float32)), dtype=np.float32)


def proteins(pdat):
    net = pdat.metadata.get("built_network")
    return tuple(net.get_inverted_input_proteins())


def g_data(pa, pb):
    if sorted(proteins(pa)) != sorted(proteins(pb)):
        return None
    xa = np.asarray(pa.x, dtype=np.float32)[:, np.argsort(proteins(pa))]
    xb = np.asarray(pb.x, dtype=np.float32)[:, np.argsort(proteins(pb))]
    return float(lattice_grid_rmse(fwd(xa), fwd(pa.y), fwd(xb), fwd(pb.y), GRID_METRICS))


rows = []
for circ, rn in KERNEL.items():
    g = group_for(rn)
    if g is None:
        print(f"{circ:16s} no HEK replicate group (measured once in HEK)")
        continue
    hek_runs = [r for r in g["runs"] if is_hek(r["xp"])]
    # one PlotData per HEK run; keep the run's xp for pairing
    surfs = []
    for run in hek_runs:
        try:
            ds = load_replicate_runs([run])
        except Exception as e:
            print(f"  [skip run] {run.get('recipe_name')}: {e}")
            continue
        if ds:
            surfs.append((run["xp"], ds[0]))
    # pairwise between DIFFERENT experiments
    npairs = 0
    for (xa, pa), (xb, pb) in combinations(surfs, 2):
        if xa == xb:
            continue
        v = g_data(pa, pb)
        if v is None or not np.isfinite(v):
            continue
        rows.append(
            dict(
                circ=circ,
                complexity="complex" if circ in COMPLEX else "simple",
                xp_a=xa,
                xp_b=xb,
                gap_days=days_between(xa, xb),
                value=v,
            )
        )
        npairs += 1
    print(f"{circ:16s} {len(surfs)} HEK runs -> {npairs} between-experiment pairs")

df = pd.DataFrame(rows)
df.to_csv(OUT / "hek_between_experiment.csv", index=False)

if len(df):
    v = df["value"].to_numpy()
    print(f"\n{'=' * 70}")
    print(
        f"HEK between-experiment reproducibility (these kernel circuits): "
        f"median {np.median(v):.3f}  [{v.min():.3f}–{v.max():.3f}]  ({len(v)} pairs, "
        f"{df.circ.nunique()} circuits)"
    )
    print(f"  simple  : {df[df.complexity == 'simple']['value'].median():.3f}")
    print(f"  complex : {df[df.complexity == 'complex']['value'].median():.3f}")
    print("\nby time gap between experiments:")
    bins = [(0, 120, "≤4 mo"), (120, 400, "4-13 mo"), (400, 10000, ">13 mo")]
    for lo, hi, lab in bins:
        s = df[(df.gap_days >= lo) & (df.gap_days < hi)]["value"]
        if len(s):
            print(
                f"  {lab:8s}: median {s.median():.3f}  [{s.min():.3f}–{s.max():.3f}]  (n={len(s)})"
            )
    print(
        "\nfor reference (from repro_analysis): ARPE-19 between-batch 0.016 (10 d, same cal); "
        "between-line 0.038; model→HEK 0.036"
    )

    # figure: HEK between-experiment vs time gap, with the ARPE batch + between-line bands
    import matplotlib as mpl

    mpl.use("Agg")
    import matplotlib.pyplot as plt

    mpl.rcParams.update(
        {
            "font.family": ["Roboto", "DejaVu Sans"],
            "savefig.dpi": 300,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
            "axes.titleweight": "bold",
        }
    )
    fig, ax = plt.subplots(figsize=(7.6, 4.8))
    ax.axhspan(0.012, 0.016, color="#e08a3c", alpha=0.14, zorder=0)
    ax.text(
        5, 0.014, "ARPE-19 within-line (10 d, same cal)", color="#b5701f", fontsize=8, va="center"
    )
    ax.axhline(0.038, color="#c44e52", ls="--", lw=1, alpha=0.7)
    ax.text(5, 0.040, "between cell line (ARPE↔CHO)", color="#c44e52", fontsize=8)
    ax.axhline(0.036, color="#3a3a3a", ls=":", lw=1, alpha=0.7)
    ax.text(720, 0.0335, "model→HEK", color="#3a3a3a", fontsize=8)
    for cplx, col in [("simple", "#7a9cc6"), ("complex", "#2f5d8f")]:
        s = df[df.complexity == cplx]
        ax.scatter(
            s["gap_days"],
            s["value"],
            s=46,
            color=col,
            alpha=0.82,
            edgecolor="white",
            lw=0.5,
            label=f"HEK↔HEK, {cplx}",
            zorder=3,
        )
    ax.set_xlabel("time gap between HEK experiments (days)")
    ax.set_ylabel("surface gRMSE (latent ruler)")
    ax.set_ylim(bottom=0)
    ax.set_title(
        "HEK between-experiment reproducibility grows with time/calibration gap\n"
        "(same kernel circuits) — looser than a matched 10-day same-line repeat",
        fontsize=10,
    )
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"F4_hek_between_experiment.{ext}", bbox_inches="tight")
    plt.close(fig)
    print("\nwrote out/hek_between_experiment.csv + out/F4_hek_between_experiment.png/pdf")
print("DONE_HEK")
