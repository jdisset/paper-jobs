# `figures/fig5/` — modules + generalization

> **Figure scope is not yet final.** The manuscript's full-build caption
> (`FigureCollection/fig5.tex`) is still a placeholder. The **confidential
> build reduces Fig 5 to panel (a) only** — the learned process modules
> (`innernodes.yaml`, default model `SMLcLblLbrN`) — and **withholds the
> Shapley cross-class transfer matrix** (`shapley.yaml`) "pending
> finalization" (see `FigureCollection/fig5_confidential.tex`). The Shapley /
> per-class-heatmap entries below are wired and runnable, but whether they
> appear in the submitted figure depends on the build.

| Entry point | Role |
|---|---|
| `measured_vs_predicted.yaml` | MVP scatter for the NSML model over the full paper training set |
| `benchmark.yaml` | Multi-model benchmark sweep (NSML / NS / NSM) over `data/benchmarks/validated_designs.yaml` |
| `innernodes.yaml` | Inner-node activations for the canonical "model trained on everything" (SMLcLblLbrN) |
| `shapley.yaml` | Single Shapley matrix figure (defaults: `full` view × `grid_rmse` (pred-gRMSE) × `excl` variant → `shapley_excl_full_regression.{pdf,svg}`) |
| `heatmap_class.yaml` | Per-class error heatmap across all 63 generalization models |
| `analysis/extract.yaml` | Extract per-condition metrics from generalization sweep models → `data/metrics.csv` |
| `analysis/plot.yaml` | Render the full broodmon sweep (3 views × 9 variants = 27 figures) from the extracted CSV |
| `analysis/generalization_fold_change.yaml` | Fold-change-from-mean heatmap |

`analysis/` is a multi-step pipeline:
1. **extract** — walk `models/generalization/*.pickle` + evaluate against
   per-class datasets → `analysis/data/metrics.csv`.
2. **plot** — slice the CSV by `view_name` + `loss_filter` to render
   `analysis/figures/{shapley,heatmap,heatmap_class}.yaml` outputs into
   `analysis/figures_out/` (gitignored).
