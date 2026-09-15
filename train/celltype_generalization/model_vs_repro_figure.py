#!/usr/bin/env python
"""Model error vs experimental reproducibility, at matched (short) time gap.

x = data-vs-data reproducibility gRMSE (how well a repeat reproduces a measurement)
y = held-out model prediction gRMSE for that circuit/line
Both on the SAME latent surface-gRMSE ruler (the dataset_table gRMSE pill metric).

Restricted to the 2026 panel (one shared calibration, <=~10-day gaps) so within-line
(ARPE-19 v1 vs v2) and across-line (ARPE-19 vs CHO) reproducibility are time-matched and
the y is a genuinely held-out, zero-shot HEK prediction for both lines (no HEK training-error
points). Reuses the reproducibility analysis CSVs (same ruler) rather than recomputing.

Inputs (from figures/fig5/celltype/reproducibility/out/):
  factor_pairs.csv      per same-circuit pair: circ, line_pair, same_line, same_cal, gap_days, value(=repro gRMSE)
  repro_comparisons.csv per arch x rung: level(4_model_*), eval_line, value(=model gRMSE)
Output: <out>/model_vs_repro.{png,pdf} + model_vs_repro_points.csv
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPRO_OUT = Path(__file__).resolve().parents[2] / "figures/fig5/celltype/reproducibility/out"


def load_model_grmse(path: Path) -> dict[tuple[str, str], float]:
    out = {}
    for r in csv.DictReader(path.open()):
        if r["level"].startswith("4_model"):
            out[(r["arch"], r["eval_line"])] = float(r["value"])
    return out


def load_repro_pairs(path: Path, max_gap: float) -> list[dict]:
    rows = []
    for r in csv.DictReader(path.open()):
        if r["same_cal"] != "True" or float(r["gap_days"]) > max_gap:
            continue
        if "HEK" in r["line_pair"]:        # HEK twins are 2yr/diff-cal -> not matched, and model->HEK is training error
            continue
        rows.append(r)
    return rows


def build_points(model, pairs):
    """One point per (circ, category, target_line): x = median matched-gap repro, y = model gRMSE."""
    # collect repro x by (circ, category)
    xacc = defaultdict(list)
    for r in pairs:
        cat = "within" if r["same_line"] == "True" else "across"
        xacc[(r["circ"], cat)].append(float(r["value"]))
    pts = []
    for (circ, cat), xs in xacc.items():
        x = median(xs)
        if cat == "within":            # ARPE v1<->v2 ; target line = ARPE19
            y = model.get((circ, "ARPE19"))
            if y is not None:
                pts.append(dict(circ=circ, cat="within", target="ARPE19", x=x, y=y, n=len(xs)))
        else:                           # ARPE<->CHO ; model is zero-shot for BOTH targets
            for line in ("ARPE19", "CHO"):
                y = model.get((circ, line))
                if y is not None:
                    pts.append(dict(circ=circ, cat="across", target=line, x=x, y=y, n=len(xs)))
    return pts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--repro-out", default=str(REPRO_OUT))
    ap.add_argument("--max-gap", type=float, default=40.0, help="matched-gap window in days")
    args = ap.parse_args()
    ro = Path(args.repro_out)
    out = Path(args.out_dir); out.mkdir(parents=True, exist_ok=True)

    model = load_model_grmse(ro / "repro_comparisons.csv")
    pairs = load_repro_pairs(ro / "factor_pairs.csv", args.max_gap)
    pts = build_points(model, pairs)

    with (out / "model_vs_repro_points.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["circ", "cat", "target", "x", "y", "n"])
        w.writeheader(); w.writerows(pts)

    within = [p for p in pts if p["cat"] == "within"]
    across = [p for p in pts if p["cat"] == "across"]
    wx = [p["x"] for p in within]; wy = [p["y"] for p in within]
    print(f"within-line: n={len(within)}  median repro={median(wx):.4f}  median model={median(wy):.4f}")
    print(f"across-line: n={len(across)}  median repro={median([p['x'] for p in across]):.4f}  median model={median([p['y'] for p in across]):.4f}")

    fig, ax = plt.subplots(figsize=(6.4, 6.0))
    hi = 0.075
    ax.plot([0, hi], [0, hi], ls="--", c="0.6", lw=1, zorder=0)
    ax.text(hi*0.97, hi*0.90, "model = repeat", color="0.5", ha="right", va="top", fontsize=9, rotation=45, rotation_mode="anchor")
    ax.text(0.015, hi*0.95, "model worse than a repeat", color="0.55", fontsize=8, va="top")
    ax.text(hi*0.97, 0.004, "model better than a repeat", color="0.55", fontsize=8, ha="right")

    # within-line floor band (the matched within-line reproducibility range)
    if wx:
        ax.axvspan(min(wx), max(wx), color="#f6a800", alpha=0.10, zorder=0)

    for p in within:
        ax.scatter(p["x"], p["y"], c="#f6a800", marker="o", s=70, edgecolor="white", lw=0.7, zorder=3)
    for p in across:
        m = "o" if p["target"] == "ARPE19" else "s"
        ax.scatter(p["x"], p["y"], c="#c0392b", marker=m, s=70, edgecolor="white", lw=0.7, zorder=3)

    from matplotlib.lines import Line2D
    leg = [
        Line2D([], [], marker="o", ls="", mfc="#f6a800", mec="white", ms=9, label="within-line repeat (ARPE-19 v1 vs v2, ~10 d)"),
        Line2D([], [], marker="o", ls="", mfc="#c0392b", mec="white", ms=9, label="across-line (ARPE-19 vs CHO) - target ARPE-19"),
        Line2D([], [], marker="s", ls="", mfc="#c0392b", mec="white", ms=9, label="across-line (ARPE-19 vs CHO) - target CHO"),
    ]
    ax.legend(handles=leg, loc="lower right", fontsize=8, frameon=False)
    ax.set_xlim(0, hi); ax.set_ylim(0, hi); ax.set_aspect("equal")
    ax.set_xlabel("experimental reproducibility gRMSE\n(data vs data, matched ~10-day gap, same calibration)")
    ax.set_ylabel("model prediction gRMSE\n(zero-shot HEK model -> the line, held out)")
    ax.set_title("Predicting an unseen cell line costs no more than\nthe between-line spread; model error is flat across both", fontsize=11)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(out / f"model_vs_repro.{ext}", bbox_inches="tight", dpi=150)
    print(f"wrote {out}/model_vs_repro.png|pdf  ({len(pts)} points)")


if __name__ == "__main__":
    main()
