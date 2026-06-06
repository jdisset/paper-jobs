#!/usr/bin/env python3
"""Cell-type transfer campaign figures. Reads the eval_<set> dirs (default under
$CAMPAIGN_EVAL, e.g. a local mirror of roy's run dir or the run dir itself on roy) and builds:
  A  CHO 3-way bars (M1 scratch / M2 transfer / M3 zero-shot), split by circuit complexity
  B  ARPE-19 vs CHO zero-shot contrast (uniformly HEK-like vs diverges-on-complex)
  C  what rescues CHO complex held-outs (backbone, coverage, both)
  D  enriched-partial effect per complex held-out circuit

Robust to missing models (stages still training) — panels skip absent bars. Run anywhere with
matplotlib; writes PNG+PDF to out/. Usage: CAMPAIGN_EVAL=/path python campaign_plots.py
"""

import os
import statistics as st
from glob import glob

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt

from celltype_parse import arch_of  # noqa: F401  (kept for per-arch labelling)
from parse_eval import group_key, load

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
ROOT = os.environ.get("CAMPAIGN_EVAL", "/home/jean/bc_training_runs/cell_types")
os.makedirs(OUT, exist_ok=True)

mpl.rcParams.update({
    "font.family": ["Roboto", "DejaVu Sans"], "figure.dpi": 150, "savefig.dpi": 300,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.labelsize": 10,
    "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 8, "legend.frameon": False,
    "pdf.fonttype": 42, "ps.fonttype": 42,
})

GREY, RED, GREEN, BLUE, PURPLE = "#6b7280", "#c44e52", "#2b8a4f", "#4c72b0", "#8452a3"


def mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return st.mean(xs) if xs else float("nan")


def collect(setname, line):
    """eval_<setname> -> {group: {'all':[per-seed ALL], 'circ':{c:[ermse...]}, 'ni':{c:n}}}."""
    base = f"{ROOT}/eval_{setname}"
    groups = {}
    for d in sorted(glob(f"{base}/*")):
        if not os.path.isdir(d):
            continue
        g = group_key(os.path.basename(d))
        data = load(d, line)
        if not data:
            continue
        slot = groups.setdefault(g, {"all": [], "circ": {}, "ni": {}})
        slot["all"].append(mean([e for _, e in data.values()]))
        for c, (ni, e) in data.items():
            slot["circ"].setdefault(c, []).append(e)
            slot["ni"][c] = ni
    return groups


def agg(slot, ni_filter=None):
    """mean eRMSE over circuits (optionally only n-input==ni_filter), averaged across seeds."""
    if slot is None:
        return float("nan"), 0.0
    if ni_filter is None:
        ms = slot["all"]
        return mean(ms), (st.pstdev(ms) if len(ms) > 1 else 0.0)
    per_seed = []
    # reconstruct per-seed means over the filtered circuits
    n = max((len(v) for v in slot["circ"].values()), default=0)
    for s in range(n):
        vals = [v[s] for c, v in slot["circ"].items() if slot["ni"].get(c) == ni_filter and s < len(v)]
        if vals:
            per_seed.append(mean(vals))
    return mean(per_seed), (st.pstdev(per_seed) if len(per_seed) > 1 else 0.0)


def bar(ax, i, m, sd, col, label=None, width=0.62):
    if m != m:
        return
    ax.bar(i, m, width, color=col, alpha=0.9, zorder=2, label=label)
    if sd > 0:
        ax.errorbar(i, m, yerr=sd, fmt="none", ecolor="#333", capsize=4, lw=1.2, zorder=4)
    ax.text(i, m, f"{m:.3f}", ha="center", va="bottom", fontsize=8, weight="bold")


THREEWAY = {
    "CHO": dict(set="remaining_cho", scratch="scratch_cho_partial_klbase", transfer="transfer_hek_cho_klbase", disp="CHO"),
    "ARPE19": dict(set="remaining_arpe19", scratch="scratch_arpe19_partial_lr0p005_klbase", transfer="transfer_hek_arpe19_lr0p005_klbase", disp="ARPE-19"),
}


def fig_3way(line):
    cfg = THREEWAY[line]
    g = collect(cfg["set"], line)
    rows = [
        ("M1 scratch\n(no HEK)", g.get(cfg["scratch"]), RED),
        ("M2 transfer\n(HEK+partial)", g.get(cfg["transfer"]), GREEN),
        ("M3 zero-shot\n(KL base)", g.get("base_kl"), GREY),
        ("non-KL base\nzero-shot", g.get("base_nonkl"), BLUE),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 4.2))
    for ax, (ni, title) in zip(axes, [(2, "simple held-outs (2-input)"), (3, "complex held-outs (3-input)")]):
        for i, (lab, slot, col) in enumerate(rows):
            m, sd = agg(slot, ni)
            bar(ax, i, m, sd, col)
        ax.set_xticks(range(len(rows)))
        ax.set_xticklabels([r[0] for r in rows])
        ax.set_title(title)
        ax.set_ylabel(f"eRMSE on held-out {cfg['disp']}")
        ax.margins(y=0.16)
    fig.suptitle(f"{cfg['disp']}: few-shot transfer vs zero-shot, by circuit complexity", weight="bold")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(f"{OUT}/{line.lower()}_3way.{ext}", bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {line.lower()}_3way")


def fig_B_contrast():
    """zero-shot eRMSE, ARPE vs CHO, simple vs complex — the 'CHO diverges on complex' panel."""
    gc = collect("remaining_cho", "CHO")
    ga = collect("remaining_arpe19", "ARPE19")
    fig, ax = plt.subplots(figsize=(5.4, 4.2))
    lines = [("ARPE-19", ga), ("CHO", gc)]
    w = 0.36
    for gi, (lab, g) in enumerate(lines):
        slot = g.get("base_nonkl")
        for k, (ni, col, nm) in enumerate([(2, "#9ec7e8", "simple"), (3, "#1f6fb4", "complex")]):
            m, sd = agg(slot, ni)
            x = gi + (k - 0.5) * w
            ax.bar(x, m, w, color=col, alpha=0.95, zorder=2, label=nm if gi == 0 else None)
            if m == m:
                ax.text(x, m, f"{m:.3f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(range(len(lines)))
    ax.set_xticklabels([l[0] for l in lines])
    ax.set_ylabel("zero-shot eRMSE (predict new line as HEK)")
    ax.set_title("ARPE-19 is HEK-like; CHO diverges on complex circuits")
    ax.legend(title="held-out", loc="upper left")
    ax.margins(y=0.14)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(f"{OUT}/contrast_zeroshot.{ext}", bbox_inches="tight")
    plt.close(fig)
    print("wrote contrast_zeroshot")


def fig_C_rescue():
    """CHO COMPLEX held-out eRMSE across the rescue strategies (backbone / coverage / both).
    Uses remaining_cho for the non-enriched models and remaining_cho_bp for the enriched ones,
    restricted to the 6 complex circuits shared by both held-out sets."""
    gc = collect("remaining_cho", "CHO")
    gcb = collect("remaining_cho_bp", "CHO")
    bars = [
        ("KL base\nzero-shot", gc.get("base_kl"), gc, GREY),
        ("non-KL base\nzero-shot", gc.get("base_nonkl"), gc, BLUE),
        ("transfer\n(KL, simple)", gc.get("transfer_hek_cho_klbase"), gc, "#7bbf93"),
        ("transfer\n(KL, +complex)", gcb.get("transfer_hek_cho_bp_klbase"), gcb, GREEN),
        ("transfer\n(nonKL, simple)", gc.get("transfer_hek_cho_nonkl"), gc, "#9db8de"),
        ("transfer\n(nonKL,+cplx,w8)", gcb.get("transfer_hek_cho_bp_nonkl_w8"), gcb, "#5a2d6e"),
        ("freeze-embed\n(nonKL)", gcb.get("embed_cho_bp_nonkl"), gcb, "#e0a030"),
    ]
    fig, ax = plt.subplots(figsize=(8.0, 4.3))
    for i, (lab, slot, _src, col) in enumerate(bars):
        m, sd = agg(slot, 3)
        bar(ax, i, m, sd, col, width=0.7)
    ax.set_xticks(range(len(bars)))
    ax.set_xticklabels([b[0] for b in bars], fontsize=8)
    ax.set_ylabel("eRMSE on CHO complex held-outs")
    ax.set_title("What rescues the complex CHO circuits: backbone + coverage")
    ax.margins(y=0.16)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(f"{OUT}/cho_complex_rescue.{ext}", bbox_inches="tight")
    plt.close(fig)
    print("wrote cho_complex_rescue")


def fig_D_enriched():
    """per complex held-out circuit: baseline partial vs enriched partial (KL base), on the
    9-circuit enriched held-out set (excludes the seeded BPBLTRv1_7)."""
    gcb = collect("remaining_cho_bp", "CHO")
    base = gcb.get("transfer_hek_cho_klbase")     # baseline partial, eval'd on the bp held-out
    enr = gcb.get("transfer_hek_cho_bp_klbase")   # enriched partial
    zs = gcb.get("base_nonkl")
    if not enr:
        print("skip cho_enriched (no enriched eval yet)")
        return
    circuits = sorted([c for c in enr["circ"] if enr["ni"].get(c) == 3])
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    x = range(len(circuits))
    w = 0.27
    for k, (slot, col, nm) in enumerate([(zs, BLUE, "non-KL zero-shot"), (base, "#7bbf93", "transfer (simple partial)"), (enr, GREEN, "transfer (+1 complex)")]):
        if not slot:
            continue
        vals = [mean(slot["circ"].get(c, [float("nan")])) for c in circuits]
        ax.bar([xi + (k - 1) * w for xi in x], vals, w, color=col, alpha=0.95, label=nm, zorder=2)
    ax.set_xticks(list(x))
    ax.set_xticklabels(circuits, rotation=35, ha="right", fontsize=8)
    ax.set_ylabel("eRMSE")
    ax.set_title("CHO complex held-outs: does one complex exemplar in the partial help?")
    ax.legend(loc="upper right")
    ax.margins(y=0.12)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(f"{OUT}/cho_enriched.{ext}", bbox_inches="tight")
    plt.close(fig)
    print("wrote cho_enriched")


def fig_methods():
    """The punchline: CHO held-out eRMSE for the 3 adaptation methods on the BEST (non-KL) backbone
    — zero-shot vs full fine-tuning vs freeze-backbone embed-only. Full-FT forgets the backbone
    (worse), freeze-embed preserves it but doesn't beat zero-shot. All n=4 on remaining_cho."""
    g = collect("remaining_cho", "CHO")
    methods = [
        ("zero-shot\n(predict as HEK)", g.get("base_nonkl"), GREY),
        ("freeze-backbone\nembed only", g.get("embed_cho_nonkl"), GREEN),
        ("full\nfine-tuning", g.get("transfer_hek_cho_nonkl"), RED),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(8.0, 4.2))
    for ax, (ni, title) in zip(axes, [(2, "simple held-outs (2-input)"), (3, "complex held-outs (3-input)")]):
        for i, (lab, slot, col) in enumerate(methods):
            m, sd = agg(slot, ni)
            bar(ax, i, m, sd, col)
        ax.set_xticks(range(len(methods)))
        ax.set_xticklabels([m[0] for m in methods])
        ax.set_title(title)
        ax.set_ylabel("eRMSE on held-out CHO")
        ax.margins(y=0.18)
    fig.suptitle("Adapting to a new cell line: full fine-tuning forgets; freezing preserves but can't beat zero-shot", weight="bold", fontsize=10)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(f"{OUT}/cho_methods.{ext}", bbox_inches="tight")
    plt.close(fig)
    print("wrote cho_methods")


if __name__ == "__main__":
    jobs = [lambda: fig_3way("CHO"), lambda: fig_3way("ARPE19"), fig_B_contrast, fig_methods, fig_C_rescue, fig_D_enriched]
    for fn in jobs:
        try:
            fn()
        except Exception as e:
            print(f"{getattr(fn, '__name__', 'fig_3way')} FAILED: {type(e).__name__}: {e}")
