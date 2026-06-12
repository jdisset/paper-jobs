#!/usr/bin/env python3
"""Figures for the cross-cell-line reproducibility analysis. Reads repro_comparisons.csv
(produced by repro_analysis.py) so plotting is decoupled from the gRMSE compute.

  F1  variance ladder        the whole story on one ruler: within-line << between-line ~ model error
  F2  generalization scatter model->new-line vs model->HEK per circuit (diagonal = perfect transfer)
  F3  per-architecture       the 8 twice-measured circuits: within-line band vs model vs between-line
"""

import re
from pathlib import Path

import matplotlib as mpl
import numpy as np
import pandas as pd

mpl.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

OUT = Path(__file__).parent / "out"
df = pd.read_csv(OUT / "repro_comparisons.csv")

mpl.rcParams.update(
    {
        "font.family": ["Roboto", "DejaVu Sans"],
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.8,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)
GREY, LGREY, ORANGE, LORANGE, RED, DGREY = (
    "#9aa0a6",
    "#c7ccd1",
    "#e08a3c",
    "#f0c39a",
    "#c44e52",
    "#3a3a3a",
)
RNG = np.random.default_rng(0)


def vals(mask):
    return df[mask]["value"].to_numpy()


def med(a):
    return float(np.median(a)) if len(a) else float("nan")


# split between-line into the clean 2026 ARPE-CHO contrast vs the HEK-involving (time-confounded) ones
line_clean = (df.level == "3_line") & (df.kind == "ARPE–CHO")
line_hek = (df.level == "3_line") & (df.kind != "ARPE–CHO")


# ============================ F1: variance ladder ==============================================
def fig_ladder():
    rungs = [
        (
            "split-half (one measurement, sampling floor)",
            vals(df.level == "0_splithalf"),
            GREY,
            "floor",
        ),
        (
            "ARPE-19 technical (two wells, same batch)",
            vals(df.level == "1_technical"),
            LORANGE,
            "repro",
        ),
        (
            "ARPE-19 between-batch (same line, ~10 d apart)",
            vals(df.level == "2_batch"),
            ORANGE,
            "repro",
        ),
        ("ARPE-19 ↔ CHO  (between line, both 2026)", vals(line_clean), RED, "line"),
        ("HEK ↔ ARPE/CHO  (between line, +2-yr gap)", vals(line_hek), "#d9a0a0", "line"),
        ("model → HEK  (in-distribution)", vals(df.level == "4_model_HEK"), DGREY, "model"),
        ("model → ARPE-19  (zero-shot)", vals(df.level == "4_model_ARPE19"), ORANGE, "model"),
        ("model → CHO  (zero-shot)", vals(df.level == "4_model_CHO"), RED, "model"),
    ]
    fig, ax = plt.subplots(figsize=(8.6, 5.4))
    repro_med = med(vals(df.level == "2_batch"))
    ax.axvspan(0, repro_med, color=ORANGE, alpha=0.08, zorder=0)
    ax.text(
        repro_med,
        -0.75,
        "  within-line\n  reproducibility",
        color="#b5701f",
        fontsize=8,
        va="bottom",
        ha="left",
    )
    for i, (_label, v, col, _grp) in enumerate(rungs):
        if not len(v):
            continue
        ys = i + RNG.uniform(-0.16, 0.16, len(v))
        ax.scatter(v, ys, s=34, color=col, alpha=0.8, edgecolor="white", linewidth=0.5, zorder=3)
        ax.plot([med(v)] * 2, [i - 0.32, i + 0.32], color="#111", lw=2.4, zorder=4)
        ax.text(
            med(v), i - 0.40, f"{med(v):.3f}", ha="center", va="bottom", fontsize=8, color="#111"
        )
    ax.set_yticks(range(len(rungs)))
    ax.set_yticklabels([r[0] for r in rungs])
    ax.set_ylim(len(rungs) - 0.4, -0.95)
    ax.set_xlabel(
        "surface gRMSE on the model's latent ruler  (lower = more reproducible / accurate)"
    )
    ax.set_xlim(left=0)
    ax.axhline(2.5, color="#ccc", lw=0.8, ls=":")
    ax.axhline(4.5, color="#ccc", lw=0.8, ls=":")
    ax.set_title("One ruler: within-line reproducibility ≪ between-line ≈ model error", pad=10)
    fig.text(
        0.985,
        0.50,
        "reproducibility    |    between cell line    |    HEK-model prediction",
        rotation=90,
        va="center",
        ha="center",
        fontsize=8,
        color="#888",
    )
    fig.tight_layout(rect=(0, 0, 0.96, 1))
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"F1_variance_ladder.{ext}", bbox_inches="tight")
    plt.close(fig)
    print("wrote F1_variance_ladder")


# ====================== F2: generalization scatter (model->line vs model->HEK) =================
def fig_generalization():
    mh = df[df.level == "4_model_HEK"].groupby("arch")["value"].median()
    ma = df[df.level == "4_model_ARPE19"].groupby("arch")["value"].median()
    mc = df[df.level == "4_model_CHO"].groupby("arch")["value"].median()
    fig, ax = plt.subplots(figsize=(6.2, 6.0))
    lim = 0.092
    ax.plot([0, lim], [0, lim], color="#bbb", lw=1.0, ls="--", zorder=1)
    ax.fill_between([0, lim], [0, lim], lim, color="#c44e52", alpha=0.04, zorder=0)
    ax.fill_between([0, lim], 0, [0, lim], color="#4a8f4a", alpha=0.04, zorder=0)
    ax.text(
        0.075, 0.020, "predicts new line\nBETTER than HEK", color="#3a7a3a", fontsize=8, ha="center"
    )
    ax.text(0.026, 0.084, "worse than HEK", color="#a23", fontsize=8, ha="center")
    for arch in mh.index:
        x = mh.get(arch, np.nan)
        for m, col in [(ma, ORANGE), (mc, RED)]:
            y = m.get(arch, np.nan)
            if np.isfinite(x) and np.isfinite(y):
                ax.scatter(x, y, s=70, color=col, alpha=0.85, edgecolor="white", lw=0.7, zorder=3)
        if np.isfinite(x):
            ax.annotate(
                re.sub(r"_out_1_1$", "", arch),
                (x, max(ma.get(arch, 0), mc.get(arch, 0))),
                fontsize=6.0,
                color="#555",
                xytext=(2, 4),
                textcoords="offset points",
            )
    ax.set_xlim(0, lim)
    ax.set_ylim(0, lim)
    ax.set_aspect("equal")
    ax.set_xlabel("model → HEK  gRMSE  (in-distribution fit)")
    ax.set_ylabel("model → new cell line  gRMSE  (zero-shot)")
    ax.set_title(
        "Zero-shot cross-line error ≈ in-distribution error\n(points on the diagonal = transfers perfectly)",
        fontsize=10.5,
    )
    leg = [
        Line2D(
            [0], [0], marker="o", color="w", markerfacecolor=ORANGE, label="HEK → ARPE-19", ms=9
        ),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=RED, label="HEK → CHO", ms=9),
    ]
    ax.legend(handles=leg, fontsize=8.5, frameon=False, loc="lower right")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"F2_generalization.{ext}", bbox_inches="tight")
    plt.close(fig)
    print("wrote F2_generalization")


# ====================== F3: per-architecture (the 8 twice-measured circuits) ====================
def fig_per_arch():
    v2 = sorted(df[df.level == "1_technical"]["arch"].unique())

    def pa(level, line=None):
        out = {}
        for a in v2:
            m = (df.arch == a) & (df.level == level)
            if line:
                m &= df.eval_line == line
            out[a] = med(df[m]["value"].to_numpy())
        return out

    tech, batch = pa("1_technical"), pa("2_batch")
    m_arpe, m_hek = pa("4_model_ARPE19", "ARPE19"), pa("4_model_HEK", "HEK")
    ac = {a: med(df[(df.arch == a) & (df.kind == "ARPE–CHO")]["value"].to_numpy()) for a in v2}
    x = np.arange(len(v2))
    fig, ax = plt.subplots(figsize=(9.6, 4.8))
    series = [
        ("ARPE-19 within-line (batch)", batch, ORANGE, "o"),
        ("ARPE-19 ↔ CHO (between line)", ac, RED, "s"),
        ("model → ARPE-19 (zero-shot)", m_arpe, "#7a5cab", "D"),
        ("model → HEK (in-dist)", m_hek, DGREY, "_"),
    ]
    for a in v2:
        ax.plot(
            [x[v2.index(a)]] * 2,
            [tech[a], max(batch[a], ac[a], m_arpe[a])],
            color="#ddd",
            lw=1,
            zorder=0,
        )
    for label, d, col, mk in series:
        ax.scatter(
            x,
            [d[a] for a in v2],
            s=64,
            color=col,
            marker=mk,
            label=label,
            edgecolor="white" if mk != "_" else col,
            lw=0.7,
            zorder=3,
        )
    band_lo = med(vals(df.level == "1_technical"))
    band_hi = med(vals(df.level == "2_batch"))
    ax.axhspan(band_lo, band_hi, color=ORANGE, alpha=0.10, zorder=0)
    ax.set_xticks(x)
    ax.set_xticklabels(v2, rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("surface gRMSE (latent ruler)")
    ax.set_ylim(bottom=0)
    ax.set_title(
        "Per circuit: HEK-model error sits at the between-line scale, well above within-line reproducibility",
        fontsize=10,
    )
    ax.legend(fontsize=8, frameon=False, ncol=2, loc="upper left")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"F3_per_architecture.{ext}", bbox_inches="tight")
    plt.close(fig)
    print("wrote F3_per_architecture")


# ====================== markdown summary table =================================================
def write_summary_md():
    def row(label, v):
        return (
            f"| {label} | {med(v):.3f} | {v.min():.3f}–{v.max():.3f} | {len(v)} |" if len(v) else ""
        )

    lines = [
        "| level | median gRMSE | range | n |",
        "|---|---|---|---|",
        row("0 · split-half (sampling floor)", vals(df.level == "0_splithalf")),
        row("1 · ARPE-19 technical (within batch)", vals(df.level == "1_technical")),
        row("2 · ARPE-19 between-batch (within line)", vals(df.level == "2_batch")),
        row("3 · ARPE-19 ↔ CHO (between line, 2026)", vals(line_clean)),
        row("3 · HEK ↔ line (between line, +2 yr)", vals(line_hek)),
        row("4 · model → HEK (in-distribution)", vals(df.level == "4_model_HEK")),
        row("4 · model → ARPE-19 (zero-shot)", vals(df.level == "4_model_ARPE19")),
        row("4 · model → CHO (zero-shot)", vals(df.level == "4_model_CHO")),
    ]
    (OUT / "ladder_summary.md").write_text("\n".join(ln for ln in lines if ln) + "\n")
    print("wrote ladder_summary.md")


if __name__ == "__main__":
    fig_ladder()
    fig_generalization()
    fig_per_arch()
    write_summary_md()
