# `figures/fig5/` — modules + generalization

| Entry point | Role |
|---|---|
| `measured_vs_predicted.yaml` | MVP scatter for the NSML model over the full paper training set |
| `benchmark.yaml` | Multi-model benchmark sweep (NSML / NS / NSM) over `data/benchmarks/validated_designs.yaml` |
| `innernodes.yaml` | Inner-node activation analysis |
| `analysis/extract.yaml` | Extract per-condition metrics from generalization sweep models → `data/metrics.csv` |
| `analysis/plot.yaml` | Render shapley + heatmap + heatmap_class figures from the extracted CSV |
| `analysis/generalization_fold_change.yaml` | Fold-change-from-mean heatmap |

`analysis/` is a multi-step pipeline:
1. **extract** — walk `models/generalization/*.pickle` + evaluate against
   per-class datasets → `analysis/data/metrics.csv`.
2. **plot** — slice the CSV by `view_name` + `loss_filter` to render
   `analysis/figures/{shapley,heatmap,heatmap_class}.yaml` outputs into
   `analysis/figures_out/` (gitignored).
