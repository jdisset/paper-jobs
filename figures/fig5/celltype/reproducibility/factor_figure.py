#!/usr/bin/env python3
"""F5: time gap vs cell line as predictors of same-circuit irreproducibility.
Reads out/factor_pairs.csv (factor_analysis.py); no DB / no model needed."""

from pathlib import Path

import matplotlib as mpl
import numpy as np
import pandas as pd

mpl.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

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
OUT = Path(__file__).parent / "out"
P = pd.read_csv(OUT / "factor_pairs.csv")

WITHIN = "#3a7d44"  # same line
BETWEEN = "#c44e52"  # different line
FLOOR = (0.012, 0.016)  # ARPE technical..between-batch (matched within-line floor)
BLINE = 0.037  # clean between-line (2026, same cal, short gap)

fig, (axA, axB) = plt.subplots(1, 2, figsize=(12.4, 5.0), gridspec_kw=dict(width_ratios=[1.5, 1]))

# ---- A: gRMSE vs time gap, same-line trend crossing the between-line band ---------------------
sl = P[P.same_line & P.gap_days.notna()].copy()
dl = P[P.diff_line & P.gap_days.notna()].copy()


def jit(n):  # multiplicative x-jitter on the log axis
    return np.exp(np.random.default_rng(0).normal(0, 0.05, n))


axA.axhspan(*FLOOR, color="#999999", alpha=0.18, zorder=0)
axA.text(
    1.05,
    FLOOR[1] + 0.001,
    "within-line floor (matched repeat, 0.012–0.016)",
    fontsize=8,
    color="#555",
)
axA.axhline(BLINE, color=BETWEEN, ls="--", lw=1.3, zorder=1)
axA.text(
    1.05,
    BLINE + 0.001,
    "between cell line (matched gap + calibration, 0.037)",
    fontsize=8,
    color=BETWEEN,
    fontweight="bold",
)
axA.scatter(
    sl.gap_days.clip(lower=1) * jit(len(sl)),
    sl.value,
    s=34,
    color=WITHIN,
    alpha=0.7,
    edgecolor="white",
    lw=0.4,
    label="same line (HEK↔HEK, ARPE↔ARPE)",
    zorder=3,
)
# diff-line points at their (small) gaps, lighter
axA.scatter(
    dl.gap_days.clip(lower=1) * jit(len(dl)),
    dl.value,
    s=26,
    color=BETWEEN,
    alpha=0.32,
    edgecolor="none",
    label="different line",
    zorder=2,
)
# same-line median trend by gap bin
bins = [(0, 31, 15), (31, 200, 90), (200, 1e5, 600)]
bx, by = [], []
for lo, hi, ctr in bins:
    s = sl.loc[(sl.gap_days > lo) & (sl.gap_days <= hi), "value"]
    if len(s):
        bx.append(ctr)
        by.append(np.median(s))
axA.plot(bx, by, "-o", color=WITHIN, lw=2.2, ms=8, zorder=4, label="same-line median trend")
axA.set_xscale("log")
axA.set_xlabel("time gap between the two experiments (days, log)")
axA.set_ylabel("surface gRMSE (irreproducibility)")
axA.set_ylim(0, max(0.10, P.value.quantile(0.97)))
axA.set_title("Within one cell line, a few months' gap exceeds a cell-line switch")
axA.legend(fontsize=8, frameon=False, loc="upper left")


# ---- B: the clean stratified effects, one baseline -------------------------------------------
def med(mask):
    v = P[mask].value.to_numpy()
    return np.median(v) if len(v) else np.nan


cells = [
    ("matched repeat\n(same line, <1mo)", med(P.same_line & (P.gap_days <= 31)), WITHIN),
    ("switch CELL LINE\n(matched gap+cal)", BLINE, BETWEEN),
    (
        "+1–7 months\n(same line)",
        med(P.same_line & (P.gap_days > 31) & (P.gap_days <= 200)),
        WITHIN,
    ),
    ("+>7 months\n(same line)", med(P.same_line & (P.gap_days > 200)), WITHIN),
]
labels = [c[0] for c in cells]
vals = [c[1] for c in cells]
cols = [c[2] for c in cells]
xb = np.arange(len(cells))
axB.bar(xb, vals, color=cols, width=0.66, edgecolor="white")
for x, v in zip(xb, vals):
    axB.text(x, v + 0.001, f"{v:.3f}", ha="center", fontsize=9, fontweight="bold")
axB.axhline(BLINE, color=BETWEEN, ls="--", lw=1, alpha=0.6)
axB.set_xticks(xb)
axB.set_xticklabels(labels, fontsize=8.5)
axB.set_ylabel("median surface gRMSE")
axB.set_ylim(0, max(vals) * 1.22)
axB.set_title("Time gap moves reproducibility more than cell line")
axB.text(
    0.5,
    0.93,
    "LMG relative importance:  time 83% · complexity 10% · cell line 7%",
    transform=axB.transAxes,
    ha="center",
    fontsize=8.2,
    color="#333",
    bbox=dict(boxstyle="round,pad=0.3", fc="#f3f3f3", ec="none"),
)

fig.suptitle(
    "Factors predicting same-circuit irreproducibility (HEK / ARPE-19 / CHO kernel, latent gRMSE ruler)",
    fontsize=11,
    fontweight="bold",
    y=1.02,
)
fig.tight_layout()
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"F5_time_vs_line.{ext}", bbox_inches="tight")
print("wrote out/F5_time_vs_line.png/pdf")
