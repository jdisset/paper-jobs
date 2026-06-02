# `figures/fig5/analysis/` — generalization analysis pipeline

Each generalization model was trained on one *condition* (a subset of
topology classes, e.g. `SMLc`) and evaluated against every subgroup.
From those predictions we ask "which classes need which training
classes to predict well?" — answered by Shapley values over players ∈
{S, M, Lc, Lbl, Lbr}, where the S player folds in N (S ⇒ N+S) via each
view's `topo_mapping`.

## Pipeline

```
            ┌──────────────────────────────────────────────┐
predictions │ paper-jobs/plot/broodmon/                    │
PDF tree ←──┤   eval_subgroup_grid.yaml                    │
            │   one prediction PDF per (model, subgroup)   │
            └──────────────────────────────────────────────┘
                              │
                              │  biocomp-extract-metrics +extract.yaml
                              ▼
                  ┌────────────────────────┐
        metrics ─►│  data/metrics.csv      │  ← SSOT for every plot
           CSV    └────────────────────────┘
                              │
                              │  biocomp-plot +plot.yaml
                              ▼
                  ┌────────────────────────┐
       figures ──►│  figures_out/*.pdf     │  ← shapley_detail, _excl, _simple
                  └────────────────────────┘
```

## Layout

```
figures/fig5/analysis/
├── README.md
├── extract.yaml                       ← biocomp-extract-metrics entry
├── plot.yaml                          ← biocomp-plot entry (all figure families)
├── generalization_fold_change.yaml    ← reproducibility wrapper for the paper panel
├── views/
│   ├── coarse.yaml                    3 players: S (=N+S), M, L
│   ├── full.yaml                      5 players: S (=N+S), M, Lc, Lbl, Lbr
│   └── l_focused.yaml                 NSM (atomic) + Lc/Lbl/Lbr
├── figures/
│   ├── shapley.yaml                   !ShapleyDetailFigure fragment
│   ├── heatmap.yaml                   !HorizontalHeatmapFigure fragment
│   └── heatmap_class.yaml             !ClassSummaryHeatmapFigure fragment
├── figures_out/                       rendered output (gitignored)
└── data/
    └── metrics.csv                    extraction output (gitignored)
```

Python side (`biocomp-tools/biocomptools/toollib/analysis/generalization/`):

| Module               | Purpose                                                            |
|----------------------|--------------------------------------------------------------------|
| `views.py`           | `GenViewConfig` + `parse_condition` (SSOT for class vocabulary)    |
| `shapley_math.py`    | Pure `compute_shapley` + log/fold/percent helpers (no plotting)    |
| `heatmap_math.py`    | Pivot/class-pivot builders + dev/log-fold helpers + col stats      |
| `pivot_build.py`     | CSV → (pivot, net_meta, row_order)                                 |
| `metrics_extract.py` | PDF walker + flat-CSV writer + `MetricsExtractJob` CLI             |
| `shapley_figure.py`  | `ShapleyDetailFigure` Pydantic figuremaker                         |
| `heatmap_figure.py`  | `HorizontalHeatmapFigure` + `ClassSummaryHeatmapFigure`            |
| `_render.py`         | Shared pictogram/heatmap/figax-stub primitives (DRY)               |

Each view × family × variant combination generates one figure. Defaults
emit 27 figures (3 views × 9 variants).

| Figure family            | Variants                                  |
|--------------------------|-------------------------------------------|
| `shapley_*`              | `detailed_main`, `detailed_excl`, `simple`|
| `heatmap_*`              | `abs`, `dev_mean`, `dev_best`             |
| `heatmap_class_*`        | `abs`, `devmean`, `devfull`               |

## Quickstart

### 1. Extract metrics from a prediction tree

```bash
biocomp-extract-metrics \
  +paper-jobs/figures/fig5/analysis/extract.yaml \
  -i $BIOCOMP_ROOT/Plots/auto/eval_subgroup_grid/predictions \
  -o paper-jobs/figures/fig5/analysis/data/metrics.csv
```

Writes one row per prediction PDF found, with both identifier columns
(`basic_set`, `condition`, `network_name`, `model_signature`,
`experiment`, `loss_type`, …) and metric columns (`grid_nrmse`,
`grid_rmse`, `grid_r_squared`, `kratio`, `excess_rmse_latent`,
`ermse_latent`, …).

### Kernel-anchored single-pair metrics

Two columns derive directly from `model_rmse_latent` and
`kernel_rmse_latent` and require no other model's predictions to be
interpretable — they describe how a model compares to the kernel-smoothed
noise floor on a *single* (model, network) pair:

| Column | Formula | Interpretation |
|---|---|---|
| `excess_rmse_latent` | `mRMSE − kRMSE` | "Model adds X latent units of RMS error on top of the irreducible noise floor." Empirically the most noise-invariant within-model (median \|corr\| with `kernel_rmse_latent` ≈ 0.20, vs 0.59 for raw RMSE). |
| `ermse_latent` (**eRMSE**) | `√max(0, mMSE − kMSE)` = `√max(0, mRMSE² − kRMSE²)` | "Model error above the kernel noise floor (kRMSE)." Noise-corrected, same units as RMSE. The canonical model-quality scalar; compares directly against **bioRMSE** (biological reproducibility, see `paper-jobs/data/replicates`). SSOT: `biocomp.metric_utils.ermse`. |

`excess_rmse_latent` can be negative, and `ermse_latent` is clamped to
zero, when the model "beats" the kernel — that's estimation noise on the
kernel RMSE, not skill; expect this for ≈ 0.2 % of rows.

### 2. Generate figures

```bash
# All three views × {detailed, excl, simple} variants, regression loss
broodmon +paper-jobs/figures/fig5/analysis/plot.yaml \
  ++output_dir=paper-jobs/figures/fig5/analysis/figures_out

# Single figure (any of the three fragments), bypassing broodmon
jeanplot +paper-jobs/figures/fig5/analysis/figures/shapley.yaml \
  ++view='!include file:paper-jobs/figures/fig5/analysis/views/full.yaml' \
  ++view_name=full ++df_path=.../metrics.csv ++output_dir=...
```

Embedded metadata: each PDF gets a JSON `Subject` field carrying the
exact view, players, marginal mode, and the resolved Shapley matrix —
inspect with `pdfinfo` or `pikepdf`.

## Customising knobs

Per-family overrides:

```bash
biocomp-plot +plot.yaml \
  ++shapley_overrides='{linthresh: 8, vmax_scale: 1.2}' \
  ++heatmap_overrides='{vector_cells: true, symlog_linthresh: 0.1}'
```

Or skip families by emptying their variant list:

```bash
biocomp-plot +plot.yaml ++heatmap_variants='[]' ++class_variants='[]'
```

Switch metric (drives axis/colorbar labels via `metric_vocab`):

```bash
biocomp-plot +plot.yaml ++metric=grid_nrmse
```

## What was ported from the v1/v2 scripts?

| Old (`paper_plots_v2.py`, 2300 lines) | New                                                       |
|---------------------------------------|-----------------------------------------------------------|
| Monolithic script                     | 8 focused modules + 5 YAML files                          |
| Parquet built off-line                | CSV extracted directly from prediction PDF metadata       |
| `_compute_shapley` (method)           | `shapley_math.compute_shapley` (pure function)            |
| `_draw_shapley_detailed`              | `ShapleyDetailFigure._draw` (Pydantic figuremaker)        |
| `generate_heatmaps`                   | `HorizontalHeatmapFigure` (abs / dev_mean / dev_best)     |
| `generate_class_summary_heatmaps`     | `ClassSummaryHeatmapFigure` (abs / devmean / devfull)     |
| View configs in one YAML              | Per-view YAML in `views/`                                 |
| `paper-plots-v2 ...`                  | `biocomp-plot +plot.yaml`                                 |
