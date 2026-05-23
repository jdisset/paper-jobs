# `plot/entry/` — multi-figure entry points

Reusable jobs that work against any dataset + model combination.
Each accepts `--dataset-file` (and usually `--model-path`) plus
optional preset bundles from `plot/defaults/`.

| File | Purpose |
|------|---------|
| `dataset_plot.yaml` | Ground-truth only — one figure per network. Alias for `dataset.yaml --mode=data`. |
| `dataset_prediction.yaml` | Per-network: `[schematic, GT, prediction, MVP]`. Alias for `dataset.yaml --mode=full`. |
| `dataset.yaml` | Underlying entry point; `--mode` picks the panel bundle. |
| `benchmark_summary.yaml` | Multi-network benchmark PDF. |
| `recipe_prediction.yaml` | Single-recipe uniform-vs-experimental. |
| `fluo_densities.yaml` | KDE/violin fluorescence densities. |
| `ern_diff_density.yaml` | ERN-difference density plot. |
| `tu_sum_density.yaml` | TU-sum density plot. |
| `activation_reference.yaml` | Activation reference curves. |
| `scaffold_circuitplot.yaml` | Circuit diagrams for every scaffold under `design/architectures/`. |
