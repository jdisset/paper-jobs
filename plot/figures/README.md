# `plot/figures/` — reusable figure templates

Each `autofig_*.yaml` in this directory builds a single `Figure` and
can be `<<: !include`'d into an entry-point job's `figures:` list
(typically under a `!deferred` + `!each`).

## Available templates

| File | Produces | Required inputs |
|------|----------|-----------------|
| `autofig_data.yaml` | Dimension-aware data plot (single panel) | `plot_data` |
| `autofig_data_only.yaml` | Same, with explicit 1-column layout | `plot_data` |
| `autofig_data_and_circuits.yaml` | Data + circuit + network diagram (3 cols) | `plot_data` |
| `autofig_pred_combined.yaml` | GT / prediction side-by-side | `ground_truth_data`, `predicted_data` |
| `autofig_benchmark_row.yaml` | Circuit / GT / Pred / metrics / distribution | `item`, `bench` |
| `autofig_benchmark_row_slices.yaml` | Benchmark row with 3×3 z-slices | `item`, `bench` |
| `autofig_benchmark_header.yaml` | Header page for a benchmark PDF | `bench` |
| `autofig_design_summary.yaml` | 4×2 design-result summary | `result` |
| `uorfmatrix_figure.yaml` | uORF matrix heatmap (`!UORFMatrixFigure` tag) | `D` |
| `pred_matrix_deferred.yaml` | Runtime matrix prediction (used by PlotLogger) | injected |
| `per_network_rows.yaml` | Per-network `autofig_dataset_row` + output wiring (include inside your own `!each` loop) | `plot_data`, `panels`, `_stem`, `_row_output_dir`, `_row_svg_dir` |

Sub-templates under `tasks/` (`circuit.yaml`, `diagram.yaml`) are task-
level fragments intended to be `<<: !include`'d inside a `plot_tasks:`
list entry.

## Required inputs are enforced

Each template now declares its inputs with `!require foo: "what it is"`.
Composition fails fast with a clear error if the entry-point forgets
to pass one.

## Adding a new figure template

1. Start the file with `!Figure` + a one-line comment describing the
   output layout.
2. Declare inputs with `!require` at the top, before `!set_default`.
3. Use `!include pkg:biocomptools:configs/plot_config/default_plotconf_v2`
   for `plot_config` (styling SSOT).
4. For dimension-aware tasks, reuse `pkg:biocomptools:configs/plots/tasks/auto`
   rather than hand-writing 1D / 2D / 3D branches.
5. Add a row to the table above.
