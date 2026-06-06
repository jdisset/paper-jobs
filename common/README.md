# `paper-jobs/common/` — paper-wide vocab, skeleton, theme

Shared building blocks every figure / plot job pulls in. Each file is a
single-responsibility SSOT; entry yamls compose them via
`<<(<): !include` (propagating) or `!include file:...@selector`.

## What's in here

| File | Role |
|---|---|
| `vocab.yaml` | `!import` block — jeanplot panels, biocomptools datasources / figuremakers, numpy, matplotlib. Defines `!PaperModel` and `!path_stem` (basename-without-ext helper). Pull in by itself for headless / non-figure jobs. |
| `pipelines.yaml` | `!paper_data`, `!paper_predict`, `!matrix_predict`, `!load_paper_dataset`, `!load_recipe_dataset` (by xp+recipe, latest calibration), `!load_figure_dataset` (file OR xp+recipe), `!network_plot_data`, `!opt_list` (from `biocomptools.jeanplot_panels.pipelines`). |
| `panels.yaml` | Paper-domain panel aliases: `!PaperFigure`, `!PaperCircuit`, `!PaperSurface2D`, `!PaperCube3D`, `!PaperUORFMatrix`, `!PaperValueHeatmap`, `!PaperSliceColumn`, `!PaperSlicePanel`, plus the dataset-row workhorses `!PaperSurface` (legacy single dim-auto surface via `auto_panel`; used by non-table modes), **`!PaperDataBlock`** (the per-topology TABLE view: a fixed 2:1 two-sub-view block, SSOT for experimental AND prediction — see **Data block** below), `!PaperMVP`, `!PaperBlurb`, `!PaperSliceGrid`, the per-topology metric chrome `!PaperBadge` / `!PaperCellTag` (round cell-type chip) / `!PaperCaption` / `!PaperRule` / `!PaperMetricCell`, and the table composer `!PaperTopologyTable` (see **Metric badges** + **Topology table** below). Extras flow through `__extras__`. `!PaperFigure` sets the base `theme` (theme.yaml@rules) and exposes a `theme_overrides` attribute for per-figure jstyle deltas. Per-surface tuning (vlims, …) is a **cascade rule keyed on the surface `id`** (`prediction` / `experimental`), not a panel knob — see the theming table below. |
| `skeleton.yaml` | The standard figure prelude. Pulls vocab + pipelines + metrics + panels, sets `output_dir`, `xlims/ylims/zlims/vlims`, `mode`, `_rescaler`, `_shared_smooth_grid`. **Most figures start here.** |
| `metrics.yaml` | SSOT `grid_metrics` mapping: the grid + smoothing settings behind the smoothed-surface metrics (model gRMSE = `grid_rmse(yhat_mean, gt_mean)`; rep gRMSE per replicate pair). Pulled by `skeleton.yaml`; the prediction jobs pass it to `build_prediction_pipeline(gridstats_params=…)` (model side) and `dataset_row.yaml` passes it to `rep_grmse_for` (replicate side), so both land on one ruler. Mirrors `biocomp.metric_utils.DEFAULT_GRIDSTATS_PARAMS`. |
| `slice_grid.yaml` | SSOT for the 3D slice/cube **structural** knobs (`slice_grid`, `slice_zrange`, `stack_*`, `cube_frac_w`) + the single `_slice_grid_kwargs` bundle the `dataset_row.yaml` template feeds to `!PaperSurface` as `grid_kwargs`. Axis lims are **not** in the bundle (cascade-owned). Pulls skeleton. Included **in place of** skeleton by `dataset.yaml` / `circuit_data.yaml` / the arpe19_cho study. |
| `plot_modes.yaml` | `--mode` knob mapping (`full / compact / prediction / data / bare_data / slices / mvp / table / gallery / bare`) to a panel list. `compact` = `[circuit, ground_truth, prediction, mvp_row]` (the clean fig4 default); `table`/`gallery` = `[diagram, circuit, ground_truth, prediction, replicates]` with `with_badges` auto-on (the per-topology row/table). Also SSOT for `layout` / `row_height` (mode-derived) and the **topology-table column vocabulary** — `_COLUMN_ORDER` (canonical column order, MUST match `dataset_row.yaml`'s cell-emission order), `_COLUMN_LABELS` (header text per kind), `_COLUMN_WIDTHS` (inches or `auto`), which derive `_table_columns` / `_table_headers` / `_table_widths` for `dataset_table.yaml`. Used by entry-point plot jobs. |
| `theme.yaml` | The paper **jstyle cascade** (`rules: !cascade:jstyle_fill`, deep-merged onto jeanplot's base themes). SSOT for ALL visual defaults keyed by selector — `SmoothPanel2D` / `CubeStackPanel` axis lims, the smoothing config as cascade-selectable `SmoothKernel` / `SmoothGrid` leaves, the **data-block** look (`DataBlockPanel` + its sub-views' margins/padding/cmaps), the metric-pill placement + palette (`MetricBadgePanel[kind=…]` for `model_grmse` / `block_grmse` / `rep_grmse` / `noise`), the round cell-type chip (`TagBadgePanel[text=…]`), the cell bands (`Container[style_class=metric-cell]` / `block-cell`), and the **per-topology table chrome** (`Table[style_class=topology-table]` → `grid`). Tune by layering this tree, or the `theme_overrides` Figure attribute (skeleton knob → `!PaperFigure`). See **Data block** + **Metric badges** + **Topology table** below. |
| `broodmon.yaml` | Shared launcher vocab (`!CliValue` helper, defaults) for paper-jobs sweeps. |
| `data/` | Tiny shared dataset YAMLs (matrix, two_input, two_tu_addition) + `ern_experiments.yaml` (SSOT ERN→matrix-experiment regex map: `ERN_XP` mapping + `!ern_xp` resolver). |

## Quickstart — a paper figure

```yaml
<<(<): !include file:$DIR/../../common/skeleton.yaml
!define figure_dir: ${DIR}                # required by skeleton's output_dir default
!set_default output_stem: my_figure

# data + network
!define D: !paper_predict
  xp_name:    .*MyExperiment
  rcp_name:   .*my_recipe
  model_path: ${model_path}
  mode:       ${mode}

# figure
figure: !PaperFigure
  children:
    - !PaperSurface2D
      D: ${D}
      vlims: ${vlims}
```

Defaults from `skeleton.yaml` (`output_dir`, `xlims`, `ylims`, `vlims`,
`mode`, `_rescaler`, `_shared_smooth_grid`, …) are already in scope. Need the
3D slice/cube knobs + `_slice_grid_kwargs` too? Include `slice_grid.yaml`
instead of `skeleton.yaml` (it pulls skeleton transitively).
`!PaperFigure` handles theme wiring + PDF/SVG twin output for you.

## Output convention — PDF primary + SVG extra

`!PaperFigure` writes `${output_dir}/${output_stem}.pdf` (primary) plus
`${output_stem}.svg`. Override the extras list via `extra_exts:`:

```yaml
figure: !PaperFigure
  extra_exts: [svg, png]    # adds .svg AND .png
```

CLI knobs:

| Flag | Effect |
|---|---|
| `-o /path` / `--output-dir=/path` | write dir for all outputs |
| `++output_stem=foo` | file stem (extensions still inferred) |

## Theming — where to tweak what

The cascade flows upstream→downstream→per-figure. Edit at the lowest
scope that does the job.

```
jeanplot:resources/themes/paper.yaml          # upstream paper preset (@_body)
   ↓ !cascade:jstyle_fill
common/theme.yaml                              # paper-jobs biocomp overrides
   ↓ piped through !PaperFigure(theme=...)
figures/figN/<file>.yaml                       # per-figure overrides
```

`!cascade:jstyle_fill` only fills unset fields; explicit fields on a
panel always win.

| Change | Edit |
|---|---|
| One panel in one figure | the field on that panel in the figure YAML |
| All paper figures (biocomp-specific) | `common/theme.yaml` |
| All paper figures (generic style) | `jeanplot:resources/themes/paper.yaml` |
| Axis lims (`xlims/ylims/zlims/vlims`) baseline | `common/theme.yaml` cascade rules (driven by the `skeleton.yaml` knobs); the cube + 2D surfaces read them from `SmoothPanel2D` / `CubeStackPanel` rules, NOT per-instance kwargs |
| Per-surface color scale (GT vs prediction, **incl. the 3D cube**) | a `theme_overrides` rule keyed on the surface `id`: `SmoothPanel2D[id=prediction]: {vlims: [...]}` (2D) and/or `"[id=prediction] CubeStackPanel": {vlims: [...]}` (3D cube). Surfaces carry stable ids `ground_truth` / `prediction` / `prediction_uniform`. Higher specificity than the baseline, so it wins. |
| Mode → panel list | `common/plot_modes.yaml` |
| Uniform subplot scale (all panels at once) | `--panel-scale N` (or `++panel_scale=N`) — skeleton SSOT (typed `!set_default:float`, so the dashed flag coerces); every `!Paper*` cell multiplies its width+height by it. Base widths are legible inches at `panel_scale=1` (2D ≈ 2.4in, a 3D cube+grid ≈ 6.5in); a `SmoothPanel3D` / `PaperSliceGrid` distributes its width across the cube + cells so the grid honors it instead of ballooning. |
| Row cell height only (dataset jobs) | `++row_height=N` (per-cell height, inches at scale=1) |
| Network-diagram / circuit cell width (dataset jobs) | `--diagram-width N` / `--circuit-width N` (inches at scale=1; default 2.5 / 3.0). Bump to give the schematics more room relative to the data surface. |

## Data block

The per-circuit view in the topology table is a **`!PaperDataBlock`** — a fixed **2:1**
(width:height) jeanplot `DataBlockPanel` that shows two square sub-views chosen by data
dim, so a row of mixed-dimension circuits reads consistently and the **same primitive
renders experimental data AND the model prediction**:

| dim | left sub-view | right sub-view |
|---|---|---|
| 1D | smooth curve (+std band) | 2D density histogram of (x, y) |
| 2D | smooth value heatmap | gradient-magnitude heatmap + gradient field (quiver) |
| 3D | data cube | R×C grid of z-slices |

The block **pins its own size** (`min == max == aspect·h × h`) and flex-fills its halves,
so it never overflows its cell — that, plus the table's auto columns, is what makes the
table robust (no schematic/slice-grid spilling into neighbors). Structural knobs are job
knobs (read at construction): `block_aspect` / `block_gap` / `block_cube_frac_w` /
`block_slice_grid` / `block_show_colorbar` (skeleton `!set_default`s, override with `++`).
Every *visual* knob is the theme cascade keyed under `DataBlockPanel` (sub-view margins,
axis-label padding, cmaps): e.g. `DataBlockPanel SmoothPanel2D: { cmap: bc_reds }`.

## Metric badges

Two pill primitives report a circuit's metrics next to its data block, both **floated**
(zero layout footprint) so cells size purely to the block and columns stay aligned:

- **`MetricBadgePanel`** — a two-cell pill (`label | value`, rounded outline). `!PaperBadge
  { kind, value }` derives the label from `kind`; `value` `None`/`NaN` → draws nothing.
- **`TagBadgePanel`** — a round single chip. `!PaperCellTag { text }` is the cell-type chip
  (`HEK293` default / `CHO` / `ARPE19`, from `recipe.cell_type` via `cell_type_for`).

The table reports ONE smoothed-surface ruler — **gRMSE** (`grid_rmse` over the lattice,
SSOT grid in `metrics.yaml@grid_metrics`, on the model's latent ruler via `model.rescaler`):

- `model_grmse` — the model vs the measured data, **averaged (RMS-pooled) over every
  ground truth / replicate** (`model_grmse_for`); the single pill on the **Prediction** cell.
- `block_grmse` — the model vs **one** replicate; floats above each Experimental block.
- `rep_grmse` — cross-replicate biological reproducibility (`rep_grmse_for`, ≥2 reps);
  top-middle of the **Experimental data** cell.
- `noise` — the kernel noise floor (`kernel_rmse_latent`); bottom-right of the cell.

**`!PaperMetricCell { content, badges, tag, caption, cell_class }`** wraps a data block (or
a row of blocks): `content` is the cell's sole layout child; `badges` (list of `{kind,
value}`), `tag` (cell-type chip), and `caption` are floating overlays. `cell_class` is the
selector the floats anchor to — `metric-cell` (the outer cell, with reserved top + bottom
badge bands) or `block-cell` (a tight per-replicate block). The Experimental cell's row of
per-replicate blocks is built in Python (`build_experimental_blocks`) — a compose-time
`!each` over the runtime gts list shares one cached composition across the table rows and
would render every row's first network.

**Floating mechanism (idiomatic jeanplot):** a child with `attached_to` set (and
`is_overlay` left `False`) is excluded from its container's layout yet still gets its own
axes, positioned by `attachment_offset` (`reference_relative` = fraction of the *target*,
`relative` = fraction of the child's *own* size, `absolute` = inches). `attached_to` is a
**dracon locator** the theme fills: `"^[style_class=metric-cell] > [!attached_to]"` — from
the pill, walk up to the enclosing cell, then onto its one layout child with no
`attached_to` (the block / the row of blocks). `block_grmse` anchors to `block-cell`
instead; nearest-ancestor (`^`) makes the nesting resolve correctly.

**Everything visual is SSOT in `theme.yaml`** as `!cascade:jstyle_fill` rules — the
templates carry no style and no attachment wiring. Each pill kind owns its corner via a
per-kind `attachment_offset` + `align` (`model_grmse` top-left, `rep_grmse` top-middle,
`noise` bottom-right, `block_grmse` over each block, `cell_type` top-right) and its palette
(`MetricBadgePanel[kind=…] {label_color, value_color}`, `TagBadgePanel[text=…] {fill}`).
The cell bands are `Container[style_class=metric-cell] / block-cell` padding. Tune any of
it here, or per-figure via the `theme_overrides` attribute.

In the row/table these wire automatically (`mode=table`/`gallery`, or `++with_badges=true`).
Values are live from the prediction stats + the loaded replicate runs (rep gRMSE computed +
cached on the fly when the replicate study's `sigma_repeat.yaml` is absent, for any group
with ≥2 biological replicates).

## Topology table

`!PaperTopologyTable` stacks per-network rows into one **aligned** table with a
header + booktabs rules — the per-topology SI table (`plot/jobs/dataset_table.yaml`).

```yaml
- !PaperTopologyTable
  headers: ${_table_headers}        # one label per active column, canonical order
  column_widths: ${_table_widths}   # inches or 'auto' (natural max across rows)
  rows:                             # one row per network
    !each(_idx) ${list(range(len(D)))}:
      - !Container
        !define:int network_index: ${_idx}
        # DIRECT value-include, NOT a `<<{+<}` deep-merge: in an `!each` row loop a
        # merge-include shares one cached composition across every row, so all rows
        # resolve `network_index` to the final loop value (every row renders the last
        # network). A direct include is copied per site. See templates/dataset_row.yaml.
        children: !include file:$DIR/../templates/dataset_row.yaml
```

- It's a real **`jeanplot.Table`** (`build_topology_table` in
  `biocomptools.jeanplot_panels.pipelines` — **structure only**: it assembles the cells
  + header text and tags the Table `style_class: topology-table`, nothing visual). The
  Table owns column alignment: every row's cell *c* shares column *c*'s width. `auto` =
  the natural max across rows, so a wide 3D cube/slice column sizes itself and narrower
  2D cells center within it. Drop any component into a cell — it composes in.
- **All chrome is a jstyle cascade** keyed on `style_class: topology-table` — the SSOT
  defaults live in **`common/theme.yaml`** (`Table[style_class=topology-table]`),
  deep-merged onto jeanplot's base `Table` grid in `jeanplot/resources/themes/default.yaml`.
  A table's borders are **one collapsed grid** described by the Table's `grid`
  (`jeanplot.core.table.GridStyle`) and drawn **once per line** by
  `jeanplot/_figure_render.py:_draw_table_grid`. Three line roles + a radius — no per-cell
  or per-row borders (the old model drew every shared edge twice, which superposed lines):
  `frame` = the four-sided outer boundary (rounds via `corner_radius`); `header` = the
  single separator below the header rows; `inner` = every interior row/column separator.
  Each role is a `{color, width, style, dash_sequence}` `LineStyle`; `header_fill`
  optionally tints the header band. Cells/rows now carry only padding, content and
  backgrounds (never grid borders). It renders because the figure renderer draws the
  Table grid + container backgrounds, not only `PlotPanel` leaves.
- Two jeanplot-core fixes make a `Table` survive a `Figure`: (1) the Figure's
  measure/layout cycle used to re-fire the Table's destructive `build_table` validator
  (via a redundant `parent` reassignment in `Container._prepare_children` / `add_child`)
  and wipe the computed column widths — now guarded by an identity check; (2)
  `build_table` is idempotent (skips the rebuild when its structural inputs are
  unchanged).
- **Style everything by editing the `grid` subtree**, not flat knobs. Edit the defaults
  in `common/theme.yaml` (`Table[style_class=topology-table]` → `grid`), or push a
  per-figure delta into the Figure's **`theme_overrides`** attribute (deep-merged onto the
  theme at render, overrides win — a real attribute, no `!define` var):

  ```yaml
  # dashed interior grid + rounded corners + a tinted header band, for one job:
  figure: !PaperFigure
    children: [ ... ]
    theme_overrides:
      "Table[style_class=topology-table]":
        grid:
          corner_radius: 0.14
          inner: { style: dashed }
          header_fill: "#e9eef2"
  ```

  (`theme_overrides` is a `jeanplot.Figure` field merged onto `theme` via
  `merge_jstyle_rules` at render. It's a skeleton knob (`!set_default theme_overrides`),
  so a figure layers a delta with a plain `!define theme_overrides: {...}` or
  `++theme_overrides='{...}'` — and every shared `plot/jobs/*` entry threads it to its
  `!PaperFigure`.)

  | want to tune | where |
  |---|---|
  | frame color/width + rounded corners | `grid.frame` (`{color, width}`) + `grid.corner_radius` |
  | interior row/column separators (incl. dashed) | `grid.inner` (`{color, width, style: dashed}`) |
  | header underline + band fill | `grid.header` (`{color, width}`) + `grid.header_fill` |
  | header label weight/size/color | `TableCell[style_class=table-header-cell]` → nested `ConstantTextPanel` |
  | cell padding / content align | nested `TableCell` → `style.padding` / `style.align_items` |
  | column width | `_COLUMN_WIDTHS` in `plot_modes.yaml` (inches or `auto`), per-kind (structural, not chrome) |
  | row height | `row_height` (mode-derived in `plot_modes.yaml`; `++row_height=2.6`) |
  | column labels | `_COLUMN_LABELS` in `plot_modes.yaml` (or `++_COLUMN_LABELS='{experimental: Measured}'`) |
  | column order (table) | `mode=table` → `[diagram, circuit, prediction, experimental]` (`plot_modes.yaml`); Prediction before Experimental |
  | data-block look + metric pills | `theme.yaml` `DataBlockPanel` / `MetricBadgePanel[…]` / `TagBadgePanel[…]` (see **Data block** + **Metric badges**) |

## Notes

- `!PaperModel` resolves model slugs against `../models/`: `designer` →
  `models/designer.pickle`; everything else → `models/generalization/<slug>.bestmodel.pickle`.
- `--xlims/ --ylims/ --zlims/ --vlims` are auto-exposed as CLI flags by
  the `!set_default` mapping form in `skeleton.yaml`.
- Mode `--mode/-M` swaps the panel set; `++panels='[ground_truth]'` is
  the escape hatch when no mode bundle fits.
