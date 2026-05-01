# `plot/figures/` — reusable figure templates + task fragments

Each `autofig_*.yaml` builds a single `!Figure`; `tasks/*.yaml`
fragments compose into a Figure's `plot_tasks` list. Templates are
`<<: !include`'d into entry-point jobs (typically inside a `!each`
+ `!deferred`).

`autofig_dataset_row.yaml` is the **canonical row template** used by
`dataset_plot` / `dataset_prediction` / `dataset_summary`. Other
`autofig_*` files are kept for back-compat / one-off use.

## Figure templates

| File | Output | Required inputs |
|------|--------|-----------------|
| `autofig_dataset_row.yaml` | **SSOT row template.** Multi-row figure: each row is an independent strip of panels, laid out via `MultiRowGridLayout`. Driven by a `rows: [[panel, ...], ...]` list. | `rows`, `output_dir`, `output_file` |
| `per_network_rows.yaml` | Thin wrapper over the row template that wires `figure_spec.{output_dir,output_file,extra_output_paths}` from per-row `!define`s. Include inside your own `!each` loop. | `plot_data`, `rows`, `_stem`, `_row_output_dir`, `_row_svg_dir` |
| `autofig_data.yaml` | Single-panel dim-aware data plot (legacy / standalone use). | `plot_data` |
| `autofig_data_only.yaml` | Same with explicit 1-column layout. | `plot_data` |
| `autofig_data_and_circuits.yaml` | Data + circuit + diagram (3 cols, legacy). | `plot_data` |
| `autofig_data_slices.yaml` | 3D data slices (legacy single-purpose). | `plot_data` |
| `autofig_pred_combined.yaml` | GT / prediction side-by-side. | `ground_truth_data`, `predicted_data` |
| `autofig_pred_slices.yaml` | Prediction slices figure. | `ground_truth_data`, `predicted_data` |
| `autofig_mvp_scatter.yaml` | Standalone MVP scatter figure. | `mvp_data` (or `mvp_global`) |
| `autofig_benchmark_row.yaml` | Circuit / GT / Pred / metrics / distribution. | `item`, `bench` |
| `autofig_benchmark_row_slices.yaml` | Benchmark row with z-slices. | `item`, `bench` |
| `autofig_benchmark_header.yaml` | Header page for a benchmark PDF. | `bench` |
| `autofig_design_summary.yaml` | 4×2 design-result summary. | `result` |
| `uorfmatrix_figure.yaml` | uORF matrix heatmap (`!UORFMatrixFigure` tag). | `D` |
| `pred_matrix_deferred.yaml` | Runtime matrix prediction (used by `PlotLogger`). | injected at runtime |

## Task fragments (`tasks/`)

The row template's `plot_tasks` are composed from atomic task
fragments. Panels expand via `expand_panel_atomics` (in
`biocomptools.toollib.figuremakers.datasetsummary`): for a given
panel descriptor and `axnum`, returns a list of atomic-task dicts
each carrying `task_file`, `axnum`, `subax_role`, `subax_spec`.

| File | Renders | Used for |
|------|---------|----------|
| `tasks/diagram_panel.yaml` | Network diagram on a single ax (`render_diagram_to_ax`) | `panel.kind == 'diagram'` |
| `tasks/circuit_panel.yaml` | Genetic circuit on a single ax (`render_circuit_to_ax`) | `panel.kind == 'circuit'` |
| `tasks/mvp_panel.yaml` | Measured-vs-predicted scatter on a single ax via SSOT `biocomp.plotting.plotting_mvp.measured_vs_predicted` | `panel.kind == 'mvp'` |
| `tasks/data/atomic_1d.yaml` | 1D histogram (full cell) | `data` panel, dim=1 |
| `tasks/data/atomic_2d.yaml` | 2D smooth heatmap (full cell) | `data` panel, dim=2 |
| `tasks/data/atomic_cube.yaml` | 3D cube view on the cube sub-axis | `data` panel, dim=3 |
| `tasks/data/atomic_slice.yaml` | One 2D z-slice on one cell of the R×C slice grid | `data` panel, dim=3 (N=R*C tasks) |
| `tasks/data/slice_2d_cell.yaml` | **SSOT for one slice cell.** Reads `_ax`, `_D`, `_z`, `_is_left_col`/`_is_bottom_row`/`_is_right_col`, `_title` from outer scope and builds the smooth_2d call (independent vlims, shared-axis tick label visibility, vertical colorbar label only on the rightmost column). Used by `atomic_slice.yaml` and `autofig_pred_slices.yaml`. | per-slice rendering |

Each atomic task targets a sub-axis via
`${FIG.subdivide(axnum, subax_spec)[role][...]}`. `FigAx.subdivide`
(in `biocomp/biocomp/plotutils.py`) is idempotent + cached by
`axnum`, so multiple atomic tasks for the same parent cell share
one subdivision pass.

Lower-level primitives in
`pkg:biocomptools:configs/plots/tasks/{1D,2D,3D_stack,auto}` are
dimension-specific PlotTask scaffolds; the `tasks/data/atomic_*`
fragments compose with them via `<<: !include`.

## 3D row knobs (set on the row template / forwarded from the entry yaml)

| Knob | Default | Purpose |
|------|---------|---------|
| `slice_grid` | `[3, 3]` | `[R, C]` shape of the side slice grid |
| `slice_zrange` | `[0.05, 0.5]` | linspaced into `R*C` z-values when `slice_zvalues` is null |
| `slice_zvalues` | `null` | explicit z-values (overrides `slice_zrange`) |
| `slice_show_title` | `true` | annotate each cell with `z=<value>` |
| `slice_show_colorbar` | `true` | per-cell colorbar |
| `slice_vgap_frac` / `slice_hgap_frac` | `0.08` / `0.18` | gaps between slice cells (`hgap` sized to fit per-cell inset colorbars) |
| `cube_slice_gap_frac` | `0.04` | horizontal gap between cube and slice grid |
| `cube_frac_w` | `0.57` | fraction of the data cell width taken by the cube view |
| `stack_n_slices` | `16` | cube view: number of internal slice planes |
| `stack_zrange` | `[0, 0.6]` | cube view: linspaced into `stack_n_slices` planes |
| `stack_zslices` | `null` | cube view: explicit z-values (overrides) |
| `stack_vlim_quantiles` | `[0.01, 0.99]` | cube view: per-call quantile fallback |

All overridable from CLI as `++knob=value` (the row template's
`!set_default`s aren't yet in the cold-`--help` flag listing — see
`plot/README.md` "CLI flag discovery: caveat").

## Adding a new figure template

1. `!Figure` + one-line comment describing layout.
2. Declare inputs with `!require` (mapping-body form for user-facing
   knobs).
3. `plot_config: !include pkg:biocomptools:configs/plot_config/default_plotconf_v2`.
4. For dim-aware tasks, prefer the atomic flow (let
   `expand_panel_atomics` dispatch) over hand-writing 1D/2D/3D
   branches.
5. Add a row to the table above.

## Adding a new panel kind

To add a `kind: foobar` panel to `panels: [...]`:

1. Drop a new task fragment at `tasks/foobar_panel.yaml` (or a
   multi-task family at `tasks/foobar/atomic_*.yaml`).
2. Extend `expand_panel_atomics` if the kind expands to multiple
   atomic tasks (cube + slices is the only current example).
3. The row template auto-dispatches via dynamic include
   (`<<: !include "tasks/${atomic['task_file']}"`); no row-template
   edit needed for single-task kinds.
