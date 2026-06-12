# `plot/templates/` — multi-panel composers

Each YAML builds a single `!Figure` from a handful of declared inputs.
Compose into entry points / figures via `<<: !include`.

`dataset_row.yaml` here is the **SSOT per-network row body**: given `network_index` it
derives the per-network plot_data / prediction / stats / mvp / replicates / metrics and
then emits the row's **cell list** (the `!Paper*` column panels, inline). Both
`plot/jobs/dataset.yaml` (one row) and `plot/jobs/dataset_table.yaml` (one row per
network, `!each`) wrap it in a row `!Container` and pull the cells in via a **DIRECT
value-include** — `!Container { !define network_index; children: !include dataset_row.yaml }`.

> ⚠️ It must be a DIRECT include, not a `<<{+<}` deep-merge. In an `!each` row loop a
> merge-include shares one cached composition across every row, so all rows resolve
> `network_index` to the final loop value (every row renders the *last* network). A
> direct value-include is copied per site. For the same reason the cells are **inline**
> in this file (no nested merge-include) and it carries no root `<<(<): !include vocab`
> / `!import` (a merge/import key would make it a mapping, not the all-`!each` list it
> must resolve to; vocab tags come from the including job, helpers are
> `register_template`'d). This is why `per_network_row.yaml` was folded in here.

| File | Output | Required inputs |
|------|--------|-----------------|
| `dataset_row.yaml` | The per-network row **cell list** (schematics + GT/pred surfaces + Experimental block(s) + metric pills + the optional `grmse_matrix` last cell); direct-included as a row Container's `children`. The Prediction block is the model on the ACTUAL experimental support (`_pred_block_data` = `build_support_prediction` over the aggregate experiment, `pred_support_cap`-subsampled); each data cell floats its gRMSE pill on top + the cell-type chip + a 2-line caption below (the Prediction caption's held-out line is gated by `_held_out` = the `held_out` knob or the structural `was_trained_on` check, and carries the per-recipe `metric_record` into the PDF metadata). The Experimental cell uses `_exp_gts` = the replicate runs aggregated PER CELL LINE (`aggregate_experiments`, default on → one block per line, a grid for cross-line; off → one block per replicate); the gRMSE matrix (gated on `with_matrix` + a model) calls `build_grmse_matrix` over `matrix_models` ∪ the per-replicate `_gts`. | `network_index` (+ host `D`, `model`, `pred`, `prediction_data`, knobs) |
| `pred_combined.yaml` | GT / prediction side-by-side. | `ground_truth_data`, `predicted_data` |
| `mvp_scatter.yaml` | Standalone MVP scatter. | `mvp_data` (or `mvp_global`) |
| `benchmark_row.yaml` | Circuit / GT / Pred / metrics / distribution. | `item`, `bench` |
| `benchmark_row_slices.yaml` | Benchmark row with z-slices. | `item`, `bench` |
| `benchmark_header.yaml` | Header page for a benchmark PDF. | `bench` |
| `design_summary.yaml` | 4×2 design-result summary. | `result` |
| `pred_matrix_deferred.yaml` | Runtime matrix prediction (used by `PlotLogger`). | injected at runtime |
| `two_input_density.yaml` | 2-input density figure body. | `density_data` |

Composers are pure templates — they declare what they need, then build
a Figure. They do not load data themselves. Pair with `!paper_data`,
`!paper_predict`, `!load_paper_dataset` from `common/pipelines.yaml`.
