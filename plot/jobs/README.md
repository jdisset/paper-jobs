# `plot/jobs/` — multi-figure entry points

Reusable jobs that work against any dataset + model combination.
Each accepts `--dataset-file` (and usually `--model-path`) plus
optional preset bundles from `plot/fragments/`.

The `dataset.yaml` family (and `circuit_data.yaml`) also accept a single circuit
addressed directly by `++experiment=<xp> ++recipe=<stem>` (instead of `-d`),
resolving the recipe + its data from the DB and auto-picking the **latest
calibration** (override with `++calibration=<iRegex>`). SSOT for "latest" is the
`latest_calibration` knob on `NetworkSelector`.

**Swapping plot axes:** `++input_order='[2,1,0]'` permutes which input maps to which
display axis (here, swap input 0 and 2). Accepts native indices, protein names
(`[mMaroon1,eBFP2,mKO2]`), or `"inv"`. It's display-only — the underlying X stays in
the network's native column order, so predictions are never scrambled. (To change
the *anchored* order itself, edit the recipe's `input_axes`.)

| File | Purpose |
|------|---------|
| `dataset_plot.yaml` | Ground-truth only — one figure per network. Alias for `dataset.yaml --mode=data`. |
| `dataset_prediction.yaml` | Per-network: `[schematic, GT, prediction, MVP]`. Alias for `dataset.yaml --mode=full`. |
| `dataset.yaml` | Underlying entry point; `--mode` picks the panel bundle. Source: `-d` file, inline `dataset`, or `++experiment/++recipe`. |
| `dataset_table.yaml` | Per-topology SI **table** (one row per network): Network · Genetic circuit · Prediction · Experimental data, plus an optional **gRMSE matrix** last column (`with_matrix`, default on — symmetric per-recipe distance matrix over `matrix_models` ∪ replicates). The Experimental cell **aggregates** all replicate runs into one surface by default (`++aggregate_experiments=false` for one block each). Shares the SSOT row body with `dataset.yaml`. |
| `circuit_data.yaml` | One circuit's measured data in a single figure: the GT row (`dataset_plot`) stacked on the fluorescence strip (`fluo_densities`). Source by `-d` file or `++experiment/++recipe` (latest calibration). |
| `benchmark_summary.yaml` | Multi-network benchmark PDF. |
| `recipe_prediction.yaml` | Inspect one recipe through a model, DB-free from its YAML: `[diagram, circuit, prediction(uniform), prediction(experimental)]`. `++recipe_path=…`; model defaults to the paper `designer.pickle`; `++show_experimental=false` drops the experimental cell. |
| `fluo_densities.yaml` | KDE/violin fluorescence densities. |
| `ern_diff_density.yaml` | ERN-difference density plot. |
| `tu_sum_density.yaml` | TU-sum density plot. |
| `activation_reference.yaml` | Activation reference curves. |
| `scaffold_circuitplot.yaml` | Circuit diagrams for every scaffold under `design/architectures/`. |

## How the per-network row is built

`dataset.yaml` composes the row **declaratively** from `!Paper*` panel objects in
`plot/templates/dataset_row.yaml` — one `!each ${opt_list(...)}` per panel kind,
selected by `panels` (the `--mode` bundle) and gated by data availability. Per-surface
tuning is a theme cascade rule keyed on the surface `id` (layer it via the
`theme_overrides` Figure attribute)
(`SmoothPanel2D[id=prediction]: {vlims: [...]}` for a 2D surface,
`"[id=prediction] CubeStackPanel": {vlims: [...]}` for the 3D cube), so there are **no**
`*_overrides` dicts and no row composer. fig6 (`figures/fig6/validate.yaml`) and
`circuit_data.yaml` use the same fragment / `!Paper*` cells.
