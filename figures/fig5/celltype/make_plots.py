#!/usr/bin/env python3
"""Paper-quality summary figures for the cell-type generalization study, straight off
data/master.csv. Four standalone panels (PNG + PDF) in out/:
  1 transfer_gap     per-circuit held-out vs seen-line error -> failure is localized
  2 few_shot         multi-seed few-shot transfer, both directions vs zero-shot
  3 ladder           HEK stays / improves, seen line is learned, held-out helped only by joint
  4 decomposition    same complex circuits, CHO vs ARPE-19: noisier data AND worse transfer
Usage: python make_plots.py
"""

import csv
import os
import statistics as st
from collections import defaultdict

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

LINE = {"HEK293FT": "#6b7280", "ARPE19": "#e8702a", "CHO": "#2b6cb0"}
LBL = {"HEK293FT": "HEK", "ARPE19": "ARPE-19", "CHO": "CHO"}
MK = {"2": "o", "3": "D"}  # marker by input count (2-input simple / 3-input complex)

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


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def mean(xs):
    xs = [x for x in xs if isinstance(x, float)]
    return st.mean(xs) if xs else float("nan")


ROWS = list(csv.DictReader(open(os.path.join(HERE, "data/master.csv"))))
for r in ROWS:
    r["e"] = fnum(r["ermse_latent"])
    r["k"] = fnum(r["kernel_rmse_latent"])


def where(**kw):
    return [r for r in ROWS if all(r[k] == str(v) for k, v in kw.items())]


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"), bbox_inches="tight")
    plt.close(fig)
    print("wrote", name)


# --- per-circuit seen vs held-out (joint @ lr0.005, seed-averaged) ----------------
pair = defaultdict(lambda: defaultdict(list))
for r in where(condition="joint", peak_lr="0.005"):
    if r["role"] in ("seen_A", "heldout_B"):
        pair[(r["cell_line"], r["circuit"], r["n_inputs"])][r["role"]].append(r["e"])
        pair[(r["cell_line"], r["circuit"], r["n_inputs"])]["k"].append(
            r["k"] if r["role"] == "heldout_B" else None
        )
PAIRS = [
    (cl, ci, ni, mean(d["seen_A"]), mean(d["heldout_B"]), mean(d["k"]))
    for (cl, ci, ni), d in pair.items()
    if d["seen_A"] and d["heldout_B"]
]


def fig1_transfer_gap():
    off = {"BPBLTRv1_7": (8, 6), "BPBLTRv1_10": (8, -9), "3Rv1_1": (8, 6), "BPv3_3": (8, -9)}
    fig, ax = plt.subplots(figsize=(4.4, 4.4))
    hi = max(max(s, h) for _, _, _, s, h, _ in PAIRS) * 1.08
    ax.plot([0, hi], [0, hi], color="#9aa0a6", lw=0.9, ls="--", zorder=0)
    ax.fill_between([0, hi], [0, hi], hi, color="#f2c3a7", alpha=0.18, zorder=0)
    ax.text(
        hi * 0.035,
        hi * 0.985,
        "transfer fails",
        color="#b65a25",
        fontsize=8.5,
        style="italic",
        va="top",
    )
    ax.text(
        hi * 0.58,
        hi * 0.40,
        "free transfer\n(on the diagonal)",
        color="#6b7280",
        fontsize=8,
        ha="center",
    )
    for cl, _ci, ni, s, h, _ in PAIRS:
        ax.scatter(
            s,
            h,
            c=LINE[cl],
            marker=MK[ni],
            s=58 if ni == "3" else 40,
            edgecolor="white",
            linewidth=0.6,
            zorder=3,
            alpha=0.95 if ni == "3" else 0.8,
        )
    for cl, ci, _ni, s, h, _ in PAIRS:
        if h - s > 0.028:
            ax.annotate(
                ci,
                (s, h),
                textcoords="offset points",
                xytext=off.get(ci, (8, -1)),
                fontsize=6.6,
                color=LINE[cl],
                va="center",
            )
    ax.set_xlim(0, hi)
    ax.set_ylim(0, hi)
    ax.set_aspect("equal")
    ax.set_xlabel("eRMSE when line fully trained  (seen)")
    ax.set_ylabel("eRMSE when line held out  (few-shot)")
    ax.set_title("Few-shot transfer is localized", pad=8)
    handles = [
        Line2D(
            [],
            [],
            marker="o",
            color="w",
            markerfacecolor=LINE[c],
            markeredgecolor="white",
            markersize=8,
            label=LBL[c],
        )
        for c in ("ARPE19", "CHO")
    ]
    handles += [
        Line2D([], [], marker=MK[n], color="w", markerfacecolor="#555", markersize=7, label=lab)
        for n, lab in (("2", "2-input (simple)"), ("3", "3-input (complex)"))
    ]
    ax.legend(handles=handles, loc="lower right", handletextpad=0.3, labelspacing=0.35)
    save(fig, "1_transfer_gap")


def fig2_few_shot():
    dirs = [("cho", "ARPE19", "CHO → ARPE-19"), ("arpe19", "CHO", "ARPE-19 → CHO")]
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    xs = [0, 1]
    for x, (la, line, _lab) in zip(xs, dirs):
        col = LINE[line]
        perseed = defaultdict(list)
        for r in where(
            condition="joint", batch="multiseed", line_a=la, role="heldout_B", cell_line=line
        ):
            perseed[r["seed"]].append(r["e"])
        seedmeans = [mean(v) for v in perseed.values()]
        l1 = mean([r["e"] for r in where(condition="L1_base", cell_line=line)])
        ax.hlines(l1, x - 0.28, x + 0.28, color=col, ls="--", lw=1.4, zorder=2)
        ax.text(x + 0.30, l1, "zero-shot", color=col, fontsize=7.5, va="center", ha="left")
        jit = [(i - (len(seedmeans) - 1) / 2) * 0.045 for i in range(len(seedmeans))]
        ax.scatter(
            [x + j for j in jit],
            seedmeans,
            c=col,
            s=26,
            alpha=0.55,
            edgecolor="white",
            linewidth=0.5,
            zorder=3,
        )
        m, sd = mean(seedmeans), st.pstdev(seedmeans)
        ax.errorbar(
            x,
            m,
            yerr=sd,
            fmt="o",
            color=col,
            ms=9,
            capsize=4,
            lw=1.8,
            markeredgecolor="white",
            markeredgewidth=0.8,
            zorder=4,
        )
        pct = (m - l1) / l1 * 100
        win = sum(v < l1 for v in seedmeans)
        ax.annotate(
            f"{pct:+.0f}%\n{win}/5 seeds win",
            (x, m),
            textcoords="offset points",
            xytext=(40, 0),
            ha="left",
            va="center",
            fontsize=8.5,
            color=("#1a7a3a" if pct < 0 else "#b23b3b"),
            weight="bold",
        )
    ax.set_xticks(xs)
    ax.set_xticklabels([d[2] for d in dirs])
    ax.set_xlim(-0.5, 1.7)
    ax.set_ylabel("held-out line eRMSE")
    ax.set_title("Transfer is robust one way, noisy the other", pad=8)
    ax.margins(y=0.18)
    save(fig, "2_few_shot")


def fig3_ladder():
    # one consistent run chain: base -> backbone_hek_cho -> joint_cho_arpe19 (seen=CHO, held=ARPE19)
    def m(cond_run, **kw):
        runkw = {"run": cond_run} if cond_run else {}
        return mean([r["e"] for r in where(**runkw, **kw)])

    hek = [
        m("base", eval_set="hek"),
        m("backbone_hek_cho", eval_set="hek"),
        m("joint_cho_arpe19_lr0p005", eval_set="hek"),
    ]
    z_cho = mean([r["e"] for r in where(condition="L1_base", cell_line="CHO")])
    z_arp = mean([r["e"] for r in where(condition="L1_base", cell_line="ARPE19")])
    seen = [
        z_cho,
        m("backbone_hek_cho", cell_line="CHO", role="seen_A"),
        m("joint_cho_arpe19_lr0p005", cell_line="CHO", role="seen_A"),
    ]
    held = [
        z_arp,
        m("backbone_hek_cho", cell_line="ARPE19"),
        m("joint_cho_arpe19_lr0p005", cell_line="ARPE19", role="heldout_B"),
    ]
    x = [0, 1, 2]
    fig, ax = plt.subplots(figsize=(4.7, 4.1))
    series = [
        ("HEK corpus (549, already known)", hek, LINE["HEK293FT"], "-", "s"),
        ("CHO  (added: full set seen)", seen, LINE["CHO"], "-", "o"),
        ("ARPE-19  (held out: partial only)", held, LINE["ARPE19"], "--", "D"),
    ]
    for lab, ys, col, ls, mk in series:
        ax.plot(
            x,
            ys,
            color=col,
            ls=ls,
            lw=2,
            marker=mk,
            ms=8,
            label=lab,
            markeredgecolor="white",
            markeredgewidth=0.8,
            zorder=3,
        )
    ax.annotate(
        "−35%",
        (2, hek[2]),
        textcoords="offset points",
        xytext=(6, 8),
        fontsize=8,
        color=LINE["HEK293FT"],
        weight="bold",
    )
    ax.set_xticks(x)
    ax.set_xticklabels(
        ["zero-shot\n(HEK only)", "+ full CHO\n(backbone)", "+ partial ARPE-19\n(joint)"]
    )
    ax.set_xlim(-0.25, 2.25)
    ax.set_ylim(0, max(z_cho, z_arp) * 1.15)
    ax.set_ylabel("eRMSE")
    ax.set_title("Adding a cell line never hurts HEK", pad=8)
    ax.legend(loc="lower center", labelspacing=0.4, bbox_to_anchor=(0.5, 0.02))
    save(fig, "3_ladder")


def fig4_decomposition():
    # same complex (3-input) circuits in both lines, held-out: split error into the data's
    # noise floor (kernel) and the model's excess (eRMSE). model_rmse = kernel (+) eRMSE in quadrature.
    metric = defaultdict(lambda: defaultdict(dict))  # circuit -> line -> {k,e}
    for r in where(condition="joint", peak_lr="0.005", role="heldout_B", n_inputs="3"):
        d = metric[r["circuit"]][r["cell_line"]]
        d.setdefault("k", []).append(r["k"])
        d.setdefault("e", []).append(r["e"])
    cis = [c for c in metric if {"CHO", "ARPE19"} <= set(metric[c])]
    cis.sort(key=lambda c: mean(metric[c]["CHO"]["k"]))  # ascending -> worst at top
    y = range(len(cis))
    fig, (axk, axe) = plt.subplots(1, 2, figsize=(7.2, 3.7), sharey=True)
    for ax, key, title, xl in [
        (axk, "k", "Data noise floor", "kernel RMSE (irreducible)"),
        (axe, "e", "Model excess error", "eRMSE (transfer failure)"),
    ]:
        for i, ci in zip(y, cis):
            a, c = mean(metric[ci]["ARPE19"][key]), mean(metric[ci]["CHO"][key])
            ax.plot([a, c], [i, i], color="#c9ccd1", lw=2, zorder=1)
            ax.scatter(a, i, c=LINE["ARPE19"], s=52, edgecolor="white", linewidth=0.7, zorder=3)
            ax.scatter(c, i, c=LINE["CHO"], s=52, edgecolor="white", linewidth=0.7, zorder=3)
        ax.set_title(title, pad=6)
        ax.set_xlabel(xl)
        ax.set_xlim(0, None)
        ax.margins(x=0.12)
    axk.set_yticks(list(y))
    axk.set_yticklabels(cis, fontsize=8)
    handles = [
        Line2D(
            [],
            [],
            marker="o",
            color="w",
            markerfacecolor=LINE[c],
            markeredgecolor="white",
            markersize=8,
            label=LBL[c],
        )
        for c in ("ARPE19", "CHO")
    ]
    axk.legend(handles=handles, loc="upper left", handletextpad=0.3, title="held-out line")
    fig.suptitle(
        "CHO's complex circuits: noisier data and worse transfer",
        y=1.0,
        fontsize=11,
        fontweight="bold",
    )
    fig.tight_layout()
    save(fig, "4_decomposition")


fig1_transfer_gap()
fig2_few_shot()
fig3_ladder()
fig4_decomposition()
print("done ->", OUT)
