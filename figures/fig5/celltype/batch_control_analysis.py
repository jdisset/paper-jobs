#!/usr/bin/env python3
"""HEK->HEK batch control vs HEK->cell-line. Puts every eval on ONE per-circuit basis:
per circuit eRMSE = MAX over its reporter-output networks (the signal channel; reference
channels sit within their own noise floor at eRMSE 0 and would otherwise halve the mean,
unlike the single-output cell-line circuits). Prints the decisive table + median/tail.

  python batch_control_analysis.py            # reads $B/eval_* on roy
"""

import glob
import json
import os
import re
import statistics as st
from collections import defaultdict

from celltype_parse import parse_net

B = os.environ.get("B", "/home/jean/bc_training_runs/cell_types")


def newest_stats(modeldir):
    sjs = glob.glob(f"{modeldir}/**/stats.json", recursive=True)
    return max(sjs, key=os.path.getmtime) if sjs else None


def per_circuit(modeldir):
    """-> {circuit_base: (signal_ermse, signal_model_rmse, signal_kernel_rmse)}"""
    sj = newest_stats(modeldir)
    if not sj:
        return {}
    chans = defaultdict(list)
    for n in json.load(open(sj))["networks"]:
        nm = n.get("network_name", "")
        base = re.sub(r"_(eBFP2|mKO2|mMaroon1|mNeonGreen|mKate|iRFP720)$", "", nm)
        chans[base].append(
            (n.get("ermse_latent"), n.get("model_rmse_latent"), n.get("kernel_rmse_latent"))
        )
    out = {}
    for base, rows in chans.items():
        rows = [r for r in rows if isinstance(r[0], (int, float))]
        if rows:
            out[base] = max(rows, key=lambda r: r[0])  # signal channel = highest eRMSE
    return out


def agg(modeldir):
    pc = per_circuit(modeldir)
    es = sorted(e for e, *_ in pc.values())
    if not es:
        return None
    return dict(
        n=len(es),
        mean=st.mean(es),
        median=st.median(es),
        p90=es[min(len(es) - 1, int(0.9 * len(es)))],
        mx=max(es),
        vals=es,
        pc=pc,
    )


ROWS = [
    ("HEK in-distribution (NoiseFloor, IN corpus)", "eval_hek_batch_nf_incorpus/base"),
    ("HEK->HEK batch, 10-day gap (uORF, IN corpus)", "eval_hek_batch_uorf_incorpus/base"),
    ("HEK->HEK batch, 10-day gap (uORF, HELD OUT)", "eval_hek_batch_uorf_heldout/base"),
    ("HEK->HEK batch, 1.5-YEAR gap (NoiseFloor, HELD OUT)", "eval_hek_batch_nf_heldout/base"),
    ("HEK->ARPE-19 zero-shot (new cell line, 2026)", "eval_remaining_arpe19/base_nonkl"),
    ("HEK->CHO zero-shot (new cell line, 2026)", "eval_remaining_cho/base_nonkl"),
]

print(f"{'comparison':54s} {'n':>3} {'mean':>7} {'med':>7} {'p90':>7} {'max':>7}")
print("-" * 92)
for label, sub in ROWS:
    a = agg(f"{B}/{sub}")
    if not a:
        print(f"{label:54s}  (no data at {sub})")
        continue
    print(
        f"{label:54s} {a['n']:>3} {a['mean']:7.4f} {a['median']:7.4f} {a['p90']:7.4f} {a['mx']:7.4f}"
    )


# split CHO/ARPE by complexity (n_inputs from network name parse via celltype_parse)
def split_line(modeldir, line):
    sj = newest_stats(modeldir)
    simp, comp = [], []
    chans = defaultdict(list)
    for n in json.load(open(sj))["networks"]:
        cl, circ, ni = parse_net(n.get("network_name", ""))
        if cl != line:
            continue
        chans[circ].append((n.get("ermse_latent"), ni))
    for rows in chans.values():
        e = max(r[0] for r in rows)
        ni = rows[0][1]
        (simp if ni == 2 else comp).append(e)
    return (st.mean(simp) if simp else float("nan"), st.mean(comp) if comp else float("nan"))


print("\ncell-line zero-shot split (signal channel):")
for line, sub in [
    ("ARPE19", "eval_remaining_arpe19/base_nonkl"),
    ("CHO", "eval_remaining_cho/base_nonkl"),
]:
    s, c = split_line(f"{B}/{sub}", line)
    print(f"  {line:8s} simple(2in)={s:.4f}  complex(3in)={c:.4f}")


def figure():
    import random
    import matplotlib as mpl

    mpl.use("Agg")
    import matplotlib.pyplot as plt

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
    GREY, LBLUE, DBLUE, ORANGE, RED = "#9aa0a6", "#7fa6cf", "#2f5d8f", "#e08a3c", "#c44e52"
    MBLUE = "#4f7fb5"
    cats = [
        ("HEK in-distribution\n(same batch, trained)", "eval_hek_batch_nf_incorpus/base", GREY),
        ("HEK→HEK same line\n10-day-gap experiment", "eval_hek_batch_uorf_heldout/base", LBLUE),
        ("HEK→HEK same line\nbandpass, 6-week gap (2026)", "eval_hek_batch_grant_b/base", MBLUE),
        ("HEK→HEK same line\n1.5-year-gap experiment", "eval_hek_batch_nf_heldout/base", DBLUE),
        ("HEK→ARPE-19\nnew cell line (zero-shot)", "eval_remaining_arpe19/base_nonkl", ORANGE),
        ("HEK→CHO\nnew cell line (zero-shot)", "eval_remaining_cho/base_nonkl", RED),
        ("HEK→iPSC\nstem cells (zero-shot)", "eval_ipsc_all/base", "#8452a3"),
    ]
    rng = random.Random(0)
    fig, ax = plt.subplots(figsize=(7.4, 4.3))
    meds = {}
    for i, (label, sub, col) in enumerate(cats):
        a = agg(f"{B}/{sub}")
        if not a:
            continue
        meds[label] = a["median"]
        ys = [i + rng.uniform(-0.16, 0.16) for _ in a["vals"]]
        ax.scatter(
            a["vals"], ys, s=26, color=col, alpha=0.75, edgecolor="white", linewidth=0.5, zorder=3
        )
        ax.plot([a["median"]] * 2, [i - 0.3, i + 0.3], color="#222", lw=2.2, zorder=4)
    # HEK between-experiment band spans the same-line held-out batch medians (10-day .. worst)
    hek_meds = [v for k, v in meds.items() if k.startswith("HEK→HEK")]
    lo, hi = (min(hek_meds), max(hek_meds)) if hek_meds else (None, None)
    if lo and hi:
        ax.axvspan(lo, hi, color=DBLUE, alpha=0.10, zorder=0)
        ax.text(
            hi + 0.004,
            2.0,
            "HEK between-\nexperiment band",
            color=DBLUE,
            fontsize=8.5,
            ha="left",
            va="center",
        )
    ax.set_yticks(range(len(cats)))
    ax.set_yticklabels([c[0] for c in cats])
    ax.set_ylim(len(cats) - 0.4, -0.7)
    ax.set_xlabel("per-circuit eRMSE (excess over noise floor; signal channel)")
    ax.set_xlim(left=0)
    ax.set_title(
        "Cross-cell-line error equals HEK batch-to-batch reproducibility", fontsize=11, pad=10
    )
    for ext in ("png", "pdf"):
        fig.savefig(
            f"{os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')}/batch_control.{ext}",
            bbox_inches="tight",
        )
    plt.close(fig)
    print("\nwrote out/batch_control.png|pdf")


if __name__ == "__main__":
    figure()
