"""PgU prediction-performance scaling plot — Dracon-driven entry point.

Invocation:
    uv run --no-project python plot_scaling.py +scaling_plot.yaml
    uv run --no-project python plot_scaling.py +scaling_plot_labeled.yaml
    uv run --no-project python plot_scaling.py +scaling_plot.yaml ++metric=grid_nrmse

Overlays:
    - random sweep: line + marker at each k mean, with min/max or std errorbars
    - handpicked scenarios: scatter (uniform color or per-scenario cmap + labels)

Everything lives in the YAML. Override any field with ``++field=value``.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated, Literal, Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgba
from pydantic import BaseModel, ConfigDict

from biocomp.metric_utils import ermse
from dracon.commandline import Arg, make_program


# Default render order for handpicked scenarios.
DEFAULT_HANDPICKED_ORDER = [
    "single", "single_8x8", "3corners", "4corners",
    "inner_4corners", "diagonal", "inner_box1", "bounding_box1",
    "full_matrix",
]


class ScalingPlotConfig(BaseModel):
    """All parameters for the scaling plot. Every field has a default; override in YAML."""
    model_config = ConfigDict(arbitrary_types_allowed=True, extra="forbid")

    # ── data sources ──────────────────────────────────────────────────────────
    random_stats: Annotated[str, Arg(help="path to random sweep stats.parquet")]
    handpicked_stats: Annotated[str, Arg(help="path to handpicked stats.parquet")]
    metric: Annotated[
        Literal["rmse", "grid_rmse", "grid_nrmse", "data_nrmse", "eRMSE"],
        Arg(help="column to plot ('eRMSE' = sqrt(mMSE - kMSE), pooled over cells)"),
    ] = "rmse"
    unseen_only: Annotated[bool, Arg(help="aggregate only over held-out matrix points")] = False

    # ── output ────────────────────────────────────────────────────────────────
    out_dir: Annotated[str, Arg(help="directory for rendered figures")]
    out_basename: Annotated[str, Arg(help="basename (no extension)")] = "scaling"
    save_formats: list[str] = ["pdf", "svg", "png"]  # extensions to write

    # ── figure ────────────────────────────────────────────────────────────────
    width: float = 12.0
    height: float = 3.0
    dpi: int = 300

    # ── axes ──────────────────────────────────────────────────────────────────
    xlabel: str = "training samples from PgU matrix"
    ylabel: str = "RMSE (latent units)"
    title: Optional[str] = None
    xscale: Literal["linear", "log"] = "linear"
    yscale: Literal["linear", "log"] = "linear"
    ylim: Optional[list[float]] = None  # [lo, hi]
    xlim: Optional[list[float]] = None
    xticks_from_data: bool = False  # ticks only at k values present (random ∪ handpicked); drops 0

    # ── random sweep style ────────────────────────────────────────────────────
    show_random: bool = True
    random_color: str = "#4171A8"
    random_marker: str = "o"
    random_markersize: float = 5.0
    random_linewidth: float = 1.5
    # spread shown for the random sweep at each k:
    #   std        — mean ± 1 std of the random draws (typical "variance" band)
    #   percentile — distribution-free band between `random_percentiles` (robust to skew)
    #   ci         — confidence interval on the MEAN: mean ± random_ci_z · SE (narrow)
    #   minmax     — full range (NOT recommended: widens with sample count, not a floor)
    #   none       — mean line only
    random_error_mode: Literal["minmax", "std", "percentile", "ci", "none"] = "std"
    random_percentiles: list[float] = [10.0, 90.0]  # used when mode="percentile"
    random_ci_z: float = 1.96  # used when mode="ci" (1.96 = 95%)
    random_elinewidth: float = 1.2
    random_capsize: float = 4.0
    random_capthick: float = 1.2
    random_error_alpha: float = 0.4  # opacity of the std/error bars only (not the mean line)
    random_label: Optional[str] = "random (mean ± std)"
    random_band: bool = False  # if True, draw a fill_between band instead of errorbars
    random_band_alpha: float = 0.15

    # ── handpicked overlay style ──────────────────────────────────────────────
    show_handpicked: bool = True
    handpicked_mode: Literal["uniform", "per_scenario"] = "uniform"
    handpicked_color: str = "#FF9560"
    handpicked_marker: str = "x"
    handpicked_size: float = 90.0
    handpicked_linewidth: float = 2.2
    handpicked_edgecolor: Optional[str] = None  # e.g. "black" for star markers
    handpicked_cmap: str = "tab10"  # used when mode="per_scenario"
    handpicked_show_labels: bool = False
    handpicked_label_fontsize: float = 8.0
    handpicked_label_color: str = "0.25"
    handpicked_label_y: float = 0.9  # axes-fraction y for the leader-label row
    handpicked_label_min_gap: float = 0.085  # min x-spacing between labels (axes frac)
    handpicked_label_rotation: float = 0.0
    handpicked_leader_color: str = "0.6"  # dashed grey leader line to each cross
    handpicked_leader_lw: float = 0.7
    handpicked_order: list[str] = DEFAULT_HANDPICKED_ORDER
    include_full_matrix: bool = True
    handpicked_label: Optional[str] = "handpicked"

    # ── legend ────────────────────────────────────────────────────────────────
    show_legend: bool = True
    legend_loc: str = "best"
    legend_fontsize: float = 9.0
    legend_ncol: int = 1
    legend_frameon: bool = False

    # ── grid / spines ─────────────────────────────────────────────────────────
    grid_x: bool = False
    grid_y: bool = True
    grid_alpha: float = 0.25
    hide_top_spine: bool = True
    hide_right_spine: bool = True

    # ── reference baselines (optional hlines) ─────────────────────────────────
    baselines_path: Optional[str] = None  # path to baselines.json
    show_noise_floor: bool = True
    noise_floor_color: str = "#666666"
    noise_floor_linestyle: str = "--"
    noise_floor_linewidth: float = 1.2
    noise_floor_label: str = "experimental noise floor"
    show_noise_floor_band: bool = False  # shaded band min–max per-cell std
    noise_floor_band_alpha: float = 0.07

    show_perfect_overfit: bool = True
    perfect_overfit_color: str = "#AA7700"
    perfect_overfit_linestyle: str = ":"
    perfect_overfit_linewidth: float = 1.2
    perfect_overfit_label: str = "perfect-overfit (k=81)"

    # ── debug ─────────────────────────────────────────────────────────────────
    print_summary: bool = True

    def run(self) -> None:
        random_df = pd.read_parquet(self.random_stats)
        hp_df = (
            pd.read_parquet(self.handpicked_stats)
            if Path(self.handpicked_stats).exists() else None
        )

        agg, random_per_run = self._aggregate_random(random_df)
        hp_per = self._aggregate_handpicked(hp_df)

        fig, ax = plt.subplots(figsize=(self.width, self.height))

        baselines = self._load_baselines()
        if baselines is not None:
            self._draw_baselines(ax, baselines)

        if self.show_random:
            self._draw_random(ax, agg)

        if self.show_handpicked and hp_per is not None and len(hp_per):
            self._draw_handpicked(ax, hp_per)

        self._finalize_axes(ax)

        # after axis limits are final, so label x-positions resolve correctly
        if (self.show_handpicked and hp_per is not None and len(hp_per)
                and self.handpicked_show_labels and self.handpicked_mode == "uniform"):
            self._draw_handpicked_leader_labels(ax, hp_per)

        if self.xticks_from_data:
            ks = set(int(k) for k in agg["k"])
            if hp_per is not None and len(hp_per):
                ks |= set(int(k) for k in hp_per["k"])
            ax.set_xticks(sorted(ks))

        out_dir = Path(self.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = out_dir / self.out_basename
        fig.tight_layout()
        written = []
        for ext in self.save_formats:
            p = stem.with_suffix(f".{ext}")
            fig.savefig(p, dpi=self.dpi, bbox_inches="tight")
            written.append(str(p))
        print("wrote " + " + ".join(written))

        if self.print_summary:
            print("\nRandom per k:")
            print(agg.to_string(index=False, formatters={
                c: "{:.4f}".format for c in ("mean", "std", "min", "max") if c in agg.columns
            }))
            if hp_per is not None and len(hp_per):
                print("\nHandpicked:")
                print(hp_per.sort_values("k").to_string(index=False, formatters={
                    "value": "{:.4f}".format
                }))

    # ── helpers ───────────────────────────────────────────────────────────────
    def _per_run_value(self, df: pd.DataFrame) -> pd.DataFrame:
        """Per (run_name, k) scalar 'value'. For eRMSE, pool model/kernel in MSE
        space across the run's matrix cells then sqrt(max(0, mMSE - kMSE)) once
        (the biocomp.metric_utils.ermse aggregation contract). Otherwise mean the
        metric column over cells."""
        sub = df[df["was_trained"] == False] if self.unseen_only else df  # noqa: E712
        if self.metric == "eRMSE":
            for col in ("model_rmse_latent", "kernel_rmse_latent"):
                assert col in sub.columns, (
                    f"eRMSE needs '{col}'; re-extract with the updated extract_stats.py."
                )
            rows = []
            for (run, k), r in sub.groupby(["run_name", "k"]):
                mmse = float(np.nanmean(r["model_rmse_latent"].to_numpy() ** 2))
                kmse = float(np.nanmean(r["kernel_rmse_latent"].to_numpy() ** 2))
                rows.append({"run_name": run, "k": int(k), "value": ermse(mmse, kmse)})
            return pd.DataFrame(rows)
        return sub.groupby(["run_name", "k"], as_index=False)[self.metric].mean().rename(columns={self.metric: "value"})

    def _aggregate_random(self, df: pd.DataFrame):
        per_run = self._per_run_value(df)
        plo, phi = self.random_percentiles
        agg = per_run.groupby("k").agg(
            mean=("value", "mean"),
            std=("value", "std"),
            min=("value", "min"),
            max=("value", "max"),
            p_lo=("value", lambda v: float(np.nanpercentile(v, plo))),
            p_hi=("value", lambda v: float(np.nanpercentile(v, phi))),
            n=("value", "count"),
        ).reset_index().sort_values("k")
        agg["sem"] = agg["std"] / np.sqrt(agg["n"].clip(lower=1))
        return agg, per_run

    def _aggregate_handpicked(self, df: Optional[pd.DataFrame]):
        if df is None or not len(df):
            return None
        per = self._per_run_value(df)
        per = per.groupby("run_name", as_index=False).agg(
            k=("k", "first"), value=("value", "mean"),
        )
        if not self.include_full_matrix:
            per = per[per["run_name"] != "full_matrix"]
        return per

    def _spread_bounds(self, agg: pd.DataFrame):
        """Lower/upper y-bounds for the random spread per the active mode."""
        m = agg["mean"]
        if self.random_error_mode == "std":
            s = agg["std"].fillna(0.0)
            return m - s, m + s
        if self.random_error_mode == "percentile":
            return agg["p_lo"], agg["p_hi"]
        if self.random_error_mode == "ci":
            half = self.random_ci_z * agg["sem"].fillna(0.0)
            return m - half, m + half
        return agg["min"], agg["max"]  # minmax

    def _draw_mean_line(self, ax, agg: pd.DataFrame) -> None:
        ax.plot(agg["k"], agg["mean"],
                color=self.random_color, linewidth=self.random_linewidth,
                marker=self.random_marker, markersize=self.random_markersize,
                label=self.random_label if self.random_label else None, zorder=3)

    def _draw_random(self, ax, agg: pd.DataFrame) -> None:
        if self.random_error_mode == "none":
            self._draw_mean_line(ax, agg)
            return

        lo, hi = self._spread_bounds(agg)
        if self.random_band:
            ax.fill_between(agg["k"], lo, hi, color=self.random_color,
                            alpha=self.random_band_alpha, zorder=2)
            self._draw_mean_line(ax, agg)
            return

        yerr = [(agg["mean"] - lo).clip(lower=0), (hi - agg["mean"]).clip(lower=0)]
        ax.errorbar(
            agg["k"], agg["mean"], yerr=yerr,
            fmt=f"{self.random_marker}-",
            color=self.random_color,
            ecolor=to_rgba(self.random_color, self.random_error_alpha),
            elinewidth=self.random_elinewidth,
            capsize=self.random_capsize,
            capthick=self.random_capthick,
            markersize=self.random_markersize,
            linewidth=self.random_linewidth,
            zorder=3,
            label=self.random_label if self.random_label else None,
        )

    def _draw_handpicked(self, ax, hp_per: pd.DataFrame) -> None:
        if self.handpicked_mode == "per_scenario":
            cmap = plt.get_cmap(self.handpicked_cmap)
            order = [s for s in self.handpicked_order if s in hp_per["run_name"].values]
            for i, scen in enumerate(order):
                row = hp_per[hp_per["run_name"] == scen].iloc[0]
                label = f"{scen} (k={int(row['k'])})" if self.handpicked_show_labels else None
                ax.scatter(
                    row["k"], row["value"],
                    marker=self.handpicked_marker,
                    color=cmap(i % 10),
                    s=self.handpicked_size,
                    linewidths=self.handpicked_linewidth,
                    edgecolor=self.handpicked_edgecolor or "black",
                    zorder=5,
                    label=label,
                )
        else:
            ax.scatter(
                hp_per["k"], hp_per["value"],
                marker=self.handpicked_marker,
                color=self.handpicked_color,
                s=self.handpicked_size,
                linewidths=self.handpicked_linewidth,
                edgecolor=self.handpicked_edgecolor,
                zorder=5,
                label=self.handpicked_label if self.handpicked_label else None,
            )
    def _draw_handpicked_leader_labels(self, ax, hp_per: pd.DataFrame) -> None:
        """Name each cross with a label in a top row, joined to its marker by a
        dashed grey leader. Labels sit above their own cross but are pushed right
        by `handpicked_label_min_gap` (axes fraction) when crosses crowd, so
        leaders stay short and don't cross."""
        rows = hp_per.sort_values("k").reset_index(drop=True)
        x0, x1 = ax.get_xlim()
        prev = -1.0
        for _, r in rows.iterrows():
            xf = (r["k"] - x0) / (x1 - x0)
            lx = min(0.98, max(xf, prev + self.handpicked_label_min_gap))
            prev = lx
            ax.annotate(
                r["run_name"],
                xy=(r["k"], r["value"]), xycoords="data",
                xytext=(lx, self.handpicked_label_y), textcoords=ax.transAxes,
                ha="center", va="bottom",
                rotation=self.handpicked_label_rotation,
                fontsize=self.handpicked_label_fontsize,
                color=self.handpicked_label_color,
                arrowprops=dict(
                    arrowstyle="-", linestyle="--",
                    color=self.handpicked_leader_color,
                    linewidth=self.handpicked_leader_lw,
                    shrinkA=2, shrinkB=4,
                ),
            )

    def _load_baselines(self):
        if not self.baselines_path:
            return None
        p = Path(self.baselines_path)
        if not p.exists():
            return None
        import json as _json
        with open(p) as f:
            return _json.load(f)

    def _draw_baselines(self, ax, baselines: dict) -> None:
        # Baselines are RMSE-valued; only show if the metric is an RMSE.
        if self.metric not in ("rmse", "grid_rmse"):
            return
        if self.metric == "rmse":
            nf = baselines.get("noise_floor_rmse")
            po = baselines.get("perfect_overfit_rmse")
            nf_min = baselines.get("noise_floor_min")
            nf_max = baselines.get("noise_floor_max")
        else:  # grid_rmse
            nf = None  # not meaningfully defined for KNN-smoothed grid
            nf_min = nf_max = None
            po = baselines.get("perfect_overfit_grid_rmse")

        if self.show_noise_floor and nf is not None:
            ax.axhline(nf, color=self.noise_floor_color,
                       linestyle=self.noise_floor_linestyle,
                       linewidth=self.noise_floor_linewidth,
                       label=self.noise_floor_label, zorder=1)
            if self.show_noise_floor_band and nf_min is not None and nf_max is not None:
                ax.axhspan(nf_min, nf_max,
                           color=self.noise_floor_color,
                           alpha=self.noise_floor_band_alpha, zorder=0)

        if self.show_perfect_overfit and po is not None:
            ax.axhline(po, color=self.perfect_overfit_color,
                       linestyle=self.perfect_overfit_linestyle,
                       linewidth=self.perfect_overfit_linewidth,
                       label=self.perfect_overfit_label, zorder=1)

    def _finalize_axes(self, ax) -> None:
        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        if self.title:
            ax.set_title(self.title)
        ax.set_xscale(self.xscale)
        ax.set_yscale(self.yscale)
        if self.xlim:
            ax.set_xlim(*self.xlim)
        if self.ylim:
            ax.set_ylim(*self.ylim)
        if self.grid_y:
            ax.grid(True, axis="y", alpha=self.grid_alpha)
        if self.grid_x:
            ax.grid(True, axis="x", alpha=self.grid_alpha)
        if self.hide_top_spine:
            ax.spines["top"].set_visible(False)
        if self.hide_right_spine:
            ax.spines["right"].set_visible(False)
        if self.show_legend:
            ax.legend(loc=self.legend_loc,
                      fontsize=self.legend_fontsize,
                      ncol=self.legend_ncol,
                      frameon=self.legend_frameon)


def main():
    prog = make_program(
        ScalingPlotConfig,
        name="plot-scaling",
        description="PgU matrix prediction scaling plot (Dracon-driven).",
    )
    config, _ = prog.parse_args(sys.argv[1:])
    assert isinstance(config, ScalingPlotConfig)
    config.run()


if __name__ == "__main__":
    main()
