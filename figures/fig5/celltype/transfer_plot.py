#!/usr/bin/env python3
"""3-way transfer-learning comparison on the 10 held-out remaining-ARPE-19 circuits:
  M1 partial-only (scratch, no HEK)  vs  M2 HEK+partial  vs  M3 HEK-only (zero-shot).
Reads the synced eval dirs under $TRANSFER_EVAL (default /tmp/transfer_eval): subdirs
`base`, `scratch_arpe19_partial_s*`, `transfer_hek_arpe19_s*`. Writes two panels to out/
and prints the headline numbers. Usage: python transfer_plot.py
"""

import json
import os
import statistics as st
from collections import defaultdict
from glob import glob

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt

from celltype_parse import parse_net

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
ROOT = os.environ.get("TRANSFER_EVAL", "/tmp/transfer_eval")
os.makedirs(OUT, exist_ok=True)

# M1 from scratch / no HEK = red; M2 HEK+partial = green (the transfer win); M3 HEK-only = grey
MODELS = [
    ("M1", "partial-ARPE-19\nonly (no HEK)", "scratch_arpe19_partial", "#c44e52"),
    ("M2", "HEK +\npartial-ARPE-19", "transfer_hek_arpe19", "#2b8a4f"),
    ("M3", "HEK only\n(zero-shot)", "base", "#6b7280"),
]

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
        "legend.fontsize": 8,
        "legend.frameon": False,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)


def mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return st.mean(xs) if xs else float("nan")


def load(modeldir):
    """ARPE-19 nets in one eval dir -> {circuit: (n_inputs, ermse)}; {} if absent."""
    sjs = glob(f"{modeldir}/**/stats.json", recursive=True)
    out = {}
    for sj in sjs:
        for n in json.load(open(sj))["networks"]:
            cl, circuit, ni = parse_net(n.get("network_name", ""))
            if cl != "ARPE19":
                continue
            out[circuit] = (ni, n.get("ermse_latent"))
    return out


def seed_runs(prefix):
    return sorted(glob(f"{ROOT}/{prefix}_s*")) or (
        [f"{ROOT}/{prefix}"] if os.path.isdir(f"{ROOT}/{prefix}") else []
    )


def collect():
    """key -> {'per_seed_mean': [...], 'per_circuit': {circuit: mean_ermse}, 'ninputs': {...}}"""
    res = {}
    for key, _lab, prefix, _col in MODELS:
        dirs = [f"{ROOT}/{prefix}"] if key == "M3" else seed_runs(prefix)
        dirs = [d for d in dirs if os.path.isdir(d)]
        percirc = defaultdict(list)
        ninputs = {}
        per_seed_mean = []
        for d in dirs:
            data = load(d)
            if not data:
                continue
            per_seed_mean.append(mean([e for _, e in data.values()]))
            for c, (ni, e) in data.items():
                percirc[c].append(e)
                ninputs[c] = ni
        res[key] = {
            "per_seed_mean": per_seed_mean,
            "per_circuit": {c: mean(v) for c, v in percirc.items()},
            "ninputs": ninputs,
            "n_runs": len(per_seed_mean),
        }
    return res


def fig_bars(res):
    fig, ax = plt.subplots(figsize=(4.6, 4.3))
    for i, (key, _lab, _prefix, col) in enumerate(MODELS):
        ms = res[key]["per_seed_mean"]
        if not ms:
            continue
        m, sd = mean(ms), (st.pstdev(ms) if len(ms) > 1 else 0.0)
        ax.bar(i, m, 0.62, color=col, alpha=0.9, zorder=2)
        if len(ms) > 1:
            ax.errorbar(i, m, yerr=sd, fmt="none", ecolor="#333", capsize=4, lw=1.3, zorder=4)
            jit = [(j - (len(ms) - 1) / 2) * 0.07 for j in range(len(ms))]
            ax.scatter([i + j for j in jit], ms, c="#222", s=16, alpha=0.7, zorder=5)
        ax.text(i, m, f"{m:.4f}", ha="center", va="bottom", fontsize=8.5, weight="bold")
    m1, m2, m3 = (mean(res[k]["per_seed_mean"]) for k in ("M1", "M2", "M3"))
    sub = []
    if m2 == m2 and m1 == m1:
        sub.append(f"vs partial-only {(m2 - m1) / m1 * 100:+.0f}%")
    if m2 == m2 and m3 == m3:
        sub.append(f"vs HEK-only {(m2 - m3) / m3 * 100:+.0f}%")
    ax.set_xticks(range(len(MODELS)))
    ax.set_xticklabels([m[1] for m in MODELS])
    ax.set_ylabel("eRMSE on held-out ARPE-19  (10 circuits)")
    ax.set_title("HEK pretraining + few-shot transfers", pad=18)
    if sub:
        ax.text(
            0.5,
            1.012,
            "HEK + partial  " + " · ".join(sub),
            transform=ax.transAxes,
            ha="center",
            va="bottom",
            fontsize=8.5,
            color="#2b8a4f",
        )
    ax.margins(y=0.16)
    for ext in ("png", "pdf"):
        fig.savefig(f"{OUT}/5_transfer_bars.{ext}", bbox_inches="tight")
    plt.close(fig)
    print("wrote 5_transfer_bars")


def fig_split(res):
    """same comparison split by held-out circuit complexity (2-input vs 3-input)."""
    groups = [("2-input\n(simple, 3 circuits)", 2), ("3-input\n(complex, 7 circuits)", 3)]
    fig, ax = plt.subplots(figsize=(5.2, 4.3))
    w = 0.26
    for gi, (_glab, ni) in enumerate(groups):
        for mi, (key, _lab, _prefix, col) in enumerate(MODELS):
            circ = res[key]["per_circuit"]
            nin = res[key]["ninputs"]
            vals = [e for c, e in circ.items() if nin.get(c) == ni]
            if not vals:
                continue
            x = gi + (mi - 1) * w
            ax.bar(
                x,
                mean(vals),
                w,
                color=col,
                alpha=0.9,
                label=_lab.replace("\n", " ") if gi == 0 else None,
                zorder=2,
            )
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([g[0] for g in groups])
    ax.set_ylabel("eRMSE on held-out ARPE-19")
    ax.set_title("Transfer helps most on the complex held-outs", pad=8)
    ax.legend(loc="upper left", labelspacing=0.3)
    ax.margins(y=0.12)
    for ext in ("png", "pdf"):
        fig.savefig(f"{OUT}/6_transfer_split.{ext}", bbox_inches="tight")
    plt.close(fig)
    print("wrote 6_transfer_split")


res = collect()
print(f"eval root: {ROOT}")
for key, lab, _prefix, _col in MODELS:
    r = res[key]
    ms = r["per_seed_mean"]
    print(
        f"  {key} {lab.replace(chr(10), ' '):28s} runs={r['n_runs']}  "
        f"mean eRMSE={mean(ms):.4f}" + (f" ± {st.pstdev(ms):.4f}" if len(ms) > 1 else "")
    )
if all(res[k]["per_seed_mean"] for k in ("M1", "M2", "M3")):
    fig_bars(res)
    fig_split(res)
else:
    print("  (some models missing — run the roy job first; partial plot skipped)")
