#!/usr/bin/env python3
"""Cross-cell-line reproducibility of the BMN circuit kernel (HEK293 / ARPE-19 / CHO).

The question the new 2026-06-04 ARPE-19 SECOND batch lets us answer that the single-batch
study could not: how does a HEK-trained model's cross-line prediction error compare to the
*within-line* reproducibility floor — and how does within-line reproducibility compare to
between-line variation?

We put every comparison on ONE ruler: smoothed dose-response surface gRMSE in the model's
latent space (`rescaler.fwd` then `lattice_grid_rmse` on the shared lattice — the exact
metric behind the dataset_table's gRMSE pills, `grid_metrics` SSOT in common/metrics.yaml).
That makes a single variance ladder, each rung a different source of disagreement:

  0 split-half   one measurement split in two           finite-sampling floor (lower bound)
  1 technical    ARPE v2 base vs v2 "-2" (same batch)    well-to-well / pipetting reproducibility
  2 batch        ARPE 2026-05-25 vs 2026-06-04           within-LINE biological reproducibility (~10 d)
  3 line         HEK vs ARPE vs CHO (data vs data)       between-CELL-LINE variation
  4 model        HEK model vs each line's data           prediction error (in-dist HEK + zero-shot ARPE/CHO)

Q1 (generalization): is model→ARPE / model→CHO ~ model→HEK, and does it sit inside the
within-line reproducibility envelope (rung 2)?
Q2 (within vs across): is between-line (rung 3) ~ within-line batch (rung 2)?

Kernel: 12 circuits (3 single-ERN, 2 cascade, 2 dual-region, 1 triple, 4 bandpass) measured
in all 3 lines; the ARPE-19 v2 batch re-measures 8 of them (no single-ERN), each twice.

Run (local py311):  BIOCOMP_SQLITE_DB_PATH=.../biocomp_celltype.sqlite python repro_analysis.py
"""

import os
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

PJ = Path(__file__).resolve().parents[4]  # .../paper-jobs
os.environ.setdefault(
    "BIOCOMP_SQLITE_DB_PATH", str(PJ / "out/celltype_repro/biocomp_celltype.sqlite")
)
OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)
MODEL = str(PJ / "models/generalization/SMLcLblLbrN.bestmodel.pickle")

# SSOT mirror of paper-jobs/common/metrics.yaml@grid_metrics (the dataset_table gRMSE ruler).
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

from biocomptools.jeanplot_panels.pipelines import load_paper_dataset  # noqa: E402
from biocomptools.toollib.figuremakers.datasetsummary import build_prediction_pipeline  # noqa: E402
from biocomptools.toollib.kernel_floor import lattice_grid_rmse  # noqa: E402

# experiment -> (line, batch). The v2 experiment is split into v2a/v2b by the "-2" file_stem.
EXP_INFO = {
    "2024-04-16_CasE_Csy4_Pgu_ratiosp": ("HEK", "hek"),
    "2023-10-01_Cascades_CCv4": ("HEK", "hek"),
    "2023-10-10_Cascades_CCv4_2": ("HEK", "hek"),
    "2023-10-31_ConstraintsV2_4": ("HEK", "hek"),
    "2024-04-09_BPv7_recombCIR": ("HEK", "hek"),
    "2023-11-17_PguConstraints1_BP_DR": ("HEK", "hek"),
    "2024-08-09_BPBRTL": ("HEK", "hek"),
    "2024-02-18_BPv4_BPv5": ("HEK", "hek"),
    "2026-07-29_HEK": ("HEK", "hek2026"),
    "2026-05-25_ARPE19": ("ARPE19", "b1"),
    "2026-06-04_ARPE19v2": ("ARPE19", "v2"),
    "2026-05-25_CHO": ("CHO", "b1"),
}


def exp_of(name):
    cands = [e for e in EXP_INFO if name.startswith(e)]
    return max(cands, key=len) if cands else None


# ---- load surfaces + model prediction (one pass) ----------------------------------------------
print("loading surfaces + running prediction ...")
D = load_paper_dataset(str(PJ / "data/cell_types/repro/all.yaml"))
model, pred, pred_data = build_prediction_pipeline(
    None, MODEL, D, gridstats_params=GRID_METRICS, device="cpu"
)
R = model.rescaler
print(f"  model {model.signature} · {len(D)} surfaces")

recs = []
for i, d in enumerate(D):
    nm = d.metadata["network_name"]
    fs = d.metadata["file_stem"]
    exp = exp_of(nm)
    assert exp is not None, f"network {nm} is not from a known kernel experiment"
    line, batch = EXP_INFO[exp]
    if batch == "v2":
        batch = "v2b" if fs.endswith("-2") else "v2a"
    net = d.metadata["built_network"]
    recs.append(
        dict(
            i=i,
            line=line,
            batch=batch,
            arch=re.sub(r"-2$", "", fs),
            n_inputs=int(net.nb_inputs),
            proteins=tuple(net.get_inverted_input_proteins()),
            name=nm,
        )
    )


def fwd(a):
    return np.asarray(R.fwd(np.asarray(a, dtype=np.float32)), dtype=np.float32)


def aligned_x(rec):
    """input cloud reordered to canonical (sorted-protein) column order, so cross-experiment
    surfaces of the same protein SET are compared axis-for-axis (recipe-anchored ordering)."""
    x = np.asarray(D[rec["i"]].x, dtype=np.float32)
    return x[:, np.argsort(rec["proteins"])]


def g_data(ra, rb):
    """data-vs-data surface gRMSE on the latent ruler; None if protein sets differ."""
    if sorted(ra["proteins"]) != sorted(rb["proteins"]):
        return None
    ya, yb = np.asarray(D[ra["i"]].y), np.asarray(D[rb["i"]].y)
    return float(
        lattice_grid_rmse(fwd(aligned_x(ra)), fwd(ya), fwd(aligned_x(rb)), fwd(yb), GRID_METRICS)
    )


def g_self(rec, seed=0):
    """split-half finite-sampling floor of a single measured surface."""
    x = aligned_x(rec)
    y = np.asarray(D[rec["i"]].y)
    idx = np.random.default_rng(seed).permutation(len(x))
    h = len(x) // 2
    a, b = idx[:h], idx[h:]
    return float(lattice_grid_rmse(fwd(x[a]), fwd(y[a]), fwd(x[b]), fwd(y[b]), GRID_METRICS))


def g_model(rec):
    """HEK-model prediction vs this measured surface (same network → native order, no align)."""
    pdi = pred_data[rec["i"]]
    if pdi is None:
        return None
    d = D[rec["i"]]
    return float(
        lattice_grid_rmse(
            fwd(pdi.x), fwd(pdi.y), fwd(np.asarray(d.x)), fwd(np.asarray(d.y)), GRID_METRICS
        )
    )


# ---- build the comparison ladder per architecture ---------------------------------------------
by_arch = defaultdict(dict)
for r in recs:
    by_arch[r["arch"]][(r["line"], r["batch"])] = r

rows = []


def emit(arch, ni, kind, level, line, value):
    if value is not None and np.isfinite(value):
        rows.append(
            dict(
                arch=arch,
                n_inputs=ni,
                complexity="complex" if ni == 3 else "simple",
                kind=kind,
                level=level,
                eval_line=line,
                value=value,
            )
        )


for arch, s in sorted(by_arch.items()):
    ni = next(iter(s.values()))["n_inputs"]
    H, A1 = s.get(("HEK", "hek")), s.get(("ARPE19", "b1"))
    H26 = s.get(("HEK", "hek2026"))
    Va, Vb, C = s.get(("ARPE19", "v2a")), s.get(("ARPE19", "v2b")), s.get(("CHO", "b1"))
    # 0 split-half floor for every available surface
    for (line, _b), r in s.items():
        emit(arch, ni, "split-half", "0_splithalf", line, g_self(r))
    # 1 technical (same ARPE batch, two wells)
    if Va and Vb:
        emit(arch, ni, "ARPE tech (v2a–v2b)", "1_technical", "ARPE19", g_data(Va, Vb))
    # 2 between-batch within ARPE-19 (2026-05-25 vs 2026-06-04)
    for v in (Va, Vb):
        if A1 and v:
            emit(arch, ni, "ARPE batch (b1–v2)", "2_batch", "ARPE19", g_data(A1, v))
    # 2 between-batch within HEK (2023/24 source vs the 2026-07-29 re-measurement)
    if H and H26:
        emit(arch, ni, "HEK batch (src-2026)", "2_batch_hek", "HEK", g_data(H, H26))
    # 3 between cell line, GAP-MATCHED (all three arms 2026, same calibration)
    if H26 and A1:
        emit(arch, ni, "HEK26-ARPE", "3_line_matched", "ARPE19", g_data(H26, A1))
    if H26 and C:
        emit(arch, ni, "HEK26-CHO", "3_line_matched", "CHO", g_data(H26, C))
    # 3 between cell line (data vs data)
    if H and A1:
        emit(arch, ni, "HEK–ARPE", "3_line", "ARPE19", g_data(H, A1))
    if H and C:
        emit(arch, ni, "HEK–CHO", "3_line", "CHO", g_data(H, C))
    if A1 and C:
        emit(arch, ni, "ARPE–CHO", "3_line", "CHO", g_data(A1, C))
    # 4 model prediction error per surface (in-dist HEK vs zero-shot ARPE/CHO)
    for (line, _b), r in s.items():
        emit(arch, ni, f"model→{line}", f"4_model_{line}", line, g_model(r))

df = pd.DataFrame(rows)
df.to_csv(OUT / "repro_comparisons.csv", index=False)
print(f"\nwrote {len(df)} comparisons -> {OUT / 'repro_comparisons.csv'}")


# ---- console summary --------------------------------------------------------------------------
def med(sub):
    v = sub["value"].to_numpy()
    return (np.median(v), v.min(), v.max(), len(v)) if len(v) else (np.nan,) * 3 + (0,)


LADDER = [
    ("0 split-half (sampling floor)", df.level == "0_splithalf"),
    ("1 ARPE technical (within batch)", df.level == "1_technical"),
    ("2 ARPE between-batch (within line)", df.level == "2_batch"),
    ("2 HEK between-batch (within line)", df.level == "2_batch_hek"),
    ("3 between cell line (+2 yr gap)", df.level == "3_line"),
    ("3 between cell line (gap-matched)", df.level == "3_line_matched"),
    ("4 model → HEK (in-distribution)", df.level == "4_model_HEK"),
    ("4 model → ARPE-19 (zero-shot)", df.level == "4_model_ARPE19"),
    ("4 model → CHO (zero-shot)", df.level == "4_model_CHO"),
]
print(
    f"\n{'=' * 78}\nVARIANCE LADDER — gRMSE on the model latent ruler (lower = more reproducible)"
)
print(f"{'rung':38s} {'all: med [min–max] (n)':30s}  simple  complex")
print("-" * 86)
sumrows = []
for label, mask in LADDER:
    sub = df[mask]
    m, lo, hi, n = med(sub)
    ms = med(sub[sub.complexity == "simple"])[0]
    mc = med(sub[sub.complexity == "complex"])[0]
    print(f"{label:38s} {m:6.3f} [{lo:5.3f}–{hi:5.3f}] (n={n:2d})  {ms:6.3f}  {mc:6.3f}")
    sumrows.append(dict(rung=label, median=m, lo=lo, hi=hi, n=n, simple=ms, complex=mc))
pd.DataFrame(sumrows).to_csv(OUT / "repro_ladder_summary.csv", index=False)
print("DONE_LADDER")
