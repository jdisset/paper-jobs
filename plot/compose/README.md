# `plot/compose/` — multi-panel composers

Each YAML builds a single `!Figure` from a handful of declared inputs.
Compose into entry points / figures via `<<: !include`.

| File | Output | Required inputs |
|------|--------|-----------------|
| `dataset_row.yaml` | Per-network row figure (the canonical row composer). | `rows`, `output_dir`, `output_file` |
| `per_network_rows.yaml` | Thin wrapper that wires the row template's `output_dir/output_file` from per-row `!define`s. Include inside an `!each` loop. | `plot_data`, `rows`, `_stem`, `_row_output_dir`, `_row_svg_dir` |
| `pred_combined.yaml` | GT / prediction side-by-side. | `ground_truth_data`, `predicted_data` |
| `mvp_scatter.yaml` | Standalone MVP scatter. | `mvp_data` (or `mvp_global`) |
| `benchmark_row.yaml` | Circuit / GT / Pred / metrics / distribution. | `item`, `bench` |
| `benchmark_row_slices.yaml` | Benchmark row with z-slices. | `item`, `bench` |
| `benchmark_header.yaml` | Header page for a benchmark PDF. | `bench` |
| `design_summary.yaml` | 4×2 design-result summary. | `result` |
| `pred_matrix_deferred.yaml` | Runtime matrix prediction (used by `PlotLogger`). | injected at runtime |
| `two_input_density.yaml` | 2-input density figure body. | `density_data` |

Composers are pure templates — they declare what they need, then build
a Figure. They do not load data themselves. Pair with `paper_data`,
`paper_predict`, `load_paper_dataset` from `common/paper_pipelines.yaml`.
