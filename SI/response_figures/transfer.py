"""Render the two SI transfer figures from the same unrounded effects."""

import argparse
import json
from pathlib import Path

import dracon
import matplotlib.pyplot as plt
import pandas as pd

from biocomptools.toollib.analysis.generalization.shapley_figure import ShapleyDetailFigure
from biocomptools.toollib.analysis.generalization.shapley_math import (
    log_to_percent,
    pairwise_agreement,
)


def pair_plot(matrix, players, model):
    fig, ax = plt.subplots(figsize=(7.5, 6.3), layout="constrained")
    pairs = pairwise_agreement(matrix, players)
    ax.set_xscale("symlog", linthresh=10)
    ax.axvline(0, color="#677883", linewidth=1)
    labels = []
    for row, (left, right, effect) in enumerate(pairs):
        value = log_to_percent(effect)
        color = model.shapley_conf.helps_color if value >= 0 else model.shapley_conf.hurts_color
        ax.hlines(row, 0, value, color=color, linewidth=2)
        ax.plot(value, row, "o", color=color, markersize=6)
        ax.annotate(
            f"{value:+.2f}%".replace("-", "−"),
            (value, row),
            xytext=(6 if value >= 0 else -6, 0),
            textcoords="offset points",
            ha="left" if value >= 0 else "right",
            va="center",
            fontsize=9,
        )
        labels.append("  /  ".join(model.view.labels[k].split(": ")[-1] for k in (left, right)))
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_xlim(-35, 950)
    ticks = [-10, 0, 10, 30, 100, 300]
    ax.set_xticks(ticks, [str(t).replace("-", "−") for t in ticks])
    ax.set_xlabel("Bidirectional nRMSE improvement (symmetric %)")
    ax.grid(axis="x", alpha=0.15)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=6)
    ax.spines[:].set_visible(False)
    return fig


def render(output_dir):
    cfg = dict(dracon.load(str(Path(__file__).with_suffix(".yaml"))))
    data = pd.read_parquet(cfg.pop("metrics"))
    data["experiment"] = data.network_name.map(json.loads(Path(cfg.pop("experiments")).read_text()))
    if data.loc[data.fine_topo_class.isin(cfg["view"]["players"]), "experiment"].isna().any():
        raise ValueError("Unmapped experiments in the SI transfer dataset")
    model = ShapleyDetailFigure(df=data, **cfg)
    matrix, players, detail = model.compute()
    figures = {
        "shapley_detail": model._draw(matrix, players, detail),
        "shapley_pairs": pair_plot(matrix, players, model),
    }
    output_dir.mkdir(exist_ok=True, parents=True)
    for name, figure in figures.items():
        # Embed text so that signed percentages survive copying from the PDF.
        with plt.rc_context({"pdf.fonttype": 42, "svg.fonttype": "none"}):
            for ext in ("pdf", "svg"):
                figure.savefig(output_dir / f"{name}.{ext}", bbox_inches="tight", pad_inches=0.08)
        plt.close(figure)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    render(parser.parse_args().output_dir)
