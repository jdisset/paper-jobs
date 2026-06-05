# `paper-jobs/common/` — paper-wide vocab, skeleton, theme

Shared building blocks every figure / plot job pulls in. Each file is a
single-responsibility SSOT; entry yamls compose them via
`<<(<): !include` (propagating) or `!include file:...@selector`.

## What's in here

| File | Role |
|---|---|
| `vocab.yaml` | `!import` block — jeanplot panels, biocomptools datasources / figuremakers, numpy, matplotlib. Defines `!PaperModel` and `!path_stem` (basename-without-ext helper). Pull in by itself for headless / non-figure jobs. |
| `pipelines.yaml` | `!paper_data`, `!paper_predict`, `!matrix_predict`, `!load_paper_dataset`, `!load_recipe_dataset` (by xp+recipe, latest calibration), `!load_figure_dataset` (file OR xp+recipe), `!network_plot_data`, `!opt_list` (from `biocomptools.jeanplot_panels.pipelines`). |
| `panels.yaml` | Paper-domain panel aliases: `!PaperFigure`, `!PaperCircuit`, `!PaperSurface2D`, `!PaperCube3D`, `!PaperUORFMatrix`, `!PaperValueHeatmap`, `!PaperSliceColumn`, `!PaperSlicePanel`, plus the dataset-row workhorses `!PaperSurface` (dim-auto GT/prediction surface via `auto_panel`; per-dim cell widths; `grid_kwargs` carries the 3D **structural** knobs only — axis lims are theme-cascade-owned), `!PaperMVP`, `!PaperBlurb`, `!PaperSliceGrid` (R×C z-slice grid; distributes its width across cells), the per-topology metric chrome `!PaperBadge` / `!PaperCaption` / `!PaperRule` / `!PaperMetricCell`, and the table composer `!PaperTopologyTable` (see **Metric badges** + **Topology table** below). Extras flow through `__extras__`. `!PaperFigure` sets the base `theme` (theme.yaml@rules) and exposes a `theme_overrides` attribute for per-figure jstyle deltas (jeanplot deep-merges it onto the theme at render). Per-surface tuning (vlims, …) is a **cascade rule keyed on the surface `id`**, not a panel knob — see the theming table below. |
| `skeleton.yaml` | The standard figure prelude. Pulls vocab + pipelines + panels, sets `output_dir`, `xlims/ylims/zlims/vlims`, `mode`, `_rescaler`, `_shared_smooth_grid`. **Most figures start here.** |
| `slice_grid.yaml` | SSOT for the 3D slice/cube **structural** knobs (`slice_grid`, `slice_zrange`, `stack_*`, `cube_frac_w`) + the single `_slice_grid_kwargs` bundle the `dataset_row.yaml` template feeds to `!PaperSurface` as `grid_kwargs`. Axis lims are **not** in the bundle (cascade-owned). Pulls skeleton. Included **in place of** skeleton by `dataset.yaml` / `circuit_data.yaml` / the arpe19_cho study. |
| `plot_modes.yaml` | `--mode` knob mapping (`full / compact / prediction / data / bare_data / slices / mvp / table / gallery / bare`) to a panel list. `compact` = `[circuit, ground_truth, prediction, mvp_row]` (the clean fig4 default); `table`/`gallery` = `[diagram, circuit, ground_truth, prediction, replicates]` with `with_badges` auto-on (the per-topology row/table). Also SSOT for `layout` / `row_height` (mode-derived) and the **topology-table column vocabulary** — `_COLUMN_ORDER` (canonical column order, MUST match `dataset_row.yaml`'s cell-emission order), `_COLUMN_LABELS` (header text per kind), `_COLUMN_WIDTHS` (inches or `auto`), which derive `_table_columns` / `_table_headers` / `_table_widths` for `dataset_table.yaml`. Used by entry-point plot jobs. |
| `theme.yaml` | The paper **jstyle cascade** (`rules: !cascade:jstyle_fill`, deep-merged onto jeanplot's base themes). SSOT for ALL visual defaults keyed by selector — `SmoothPanel2D` / `CubeStackPanel` axis lims, the smoothing config as cascade-selectable `SmoothKernel` / `SmoothGrid` leaves (the kernel is the cross-peer SSOT shared by every 2D grid + `SmoothPanel1D`; values still derive from skeleton's `_shared_smooth_grid` so per-figure `_smooth_overrides` keep flowing), `MetricBadgePanel[kind=…]` palette + size, and the **per-topology table chrome** (`Table[style_class=topology-table]` + nested `TableCell` / `TableRow` / header rules: frame, grid, dashed rows, rounded corners, header band). Tune by layering this tree, or the `theme_overrides` Figure attribute (skeleton knob → `!PaperFigure`). See **Topology table** + **Metric badges** below. |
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

## Metric badges

Pill-shaped two-cell badges (a colored `label` cell + a lighter `value` cell,
straight divider, single rounded outline) used in the per-topology row/table to
report a metric next to the surface it belongs to. Drawn by the themeable
`MetricBadgePanel` (`biocomptools/jeanplot_panels/metric_badge.py`); the
`!PaperBadge` alias derives the label from `kind`.

```yaml
# one pill — colors come from the theme palette (see below), label from kind
- !PaperBadge { kind: ermse, value: 0.082 }
# kinds: ermse | noise_floor | rep_noise   (extend the palette to add more)
```

- **`!PaperBadge { kind, value }`** — one pill. `value` `None` → draws nothing
  (graceful when a metric is unavailable, e.g. a circuit with no replicate group).
- **`!PaperCaption { text }`** — a centered one-line caption (model name, replicate
  count); reuses `ConstantTextPanel`.
- **`!PaperRule`** — a horizontal booktabs rule (table chrome; rules must be panels
  because the Figure renderer only draws `PlotPanel` leaves).
- **`!PaperMetricCell { content, badge, caption }`** — the pill on **top**, the main
  panel below, an optional caption under it (the GT / prediction / replicate cells).
  Badge-on-top + the table's top-aligned cells keep the GT / prediction surfaces lined
  up across columns no matter how many badges/captions a cell carries.

**Palette + size are SSOT in `theme.yaml`** — per-kind colors are a `!cascade:jstyle_fill`
rule (`MetricBadgePanel[kind=ermse] { label_color, value_color }`, …); the bare
`MetricBadgePanel` rule sets `badge_height` / `font_size`. Edit hues + size there.

In the row/table these are wired automatically (`mode=table`/`gallery`, or
`++with_badges=true`): noise floor → ground truth, eRMSE + model name → prediction,
rep noise + count → replicates. Values are live (prediction stats
`kernel_rmse_latent` / `ermse_latent`; rep noise = biological `ermse_pooled` from the
replicate study's `sigma_repeat.yaml`, **computed + cached on the fly** from the loaded
replicate runs when that file is missing, so the rep-noise pill shows for any group with
≥2 biological replicates).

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
  hierarchy + every default value lives in **`common/theme.yaml`**
  (`Table[style_class=topology-table]`), deep-merged onto jeanplot's base `Table` rules
  in `jeanplot/resources/themes/default.yaml`. The chrome is split across component
  levels so **row vs column separators style independently** (one `CellStyle` carries a
  single border color/style for all its drawn sides): COLUMN separators = each cell's
  left/right border; ROW separators = each `TableRow`'s top/bottom border (set
  `border_style: dashed` there for dashed rows); the HEADER band = a filled, bold
  `table-header-row` + a heavier underline; the OUTER frame = the Table's own border
  (`corner_radius` for rounded corners). Cells top-align (`align_items: start` in the
  cascade) so the GT / prediction surfaces line up across columns regardless of
  badges/captions. It renders because the figure renderer draws container/cell borders +
  backgrounds, not only `PlotPanel` leaves (`jeanplot/_figure_render.py:_draw_chrome`,
  which also honors `border_style`/`dash_sequence` for dashing and `corner_radius`).
- Two jeanplot-core fixes make a `Table` survive a `Figure`: (1) the Figure's
  measure/layout cycle used to re-fire the Table's destructive `build_table` validator
  (via a redundant `parent` reassignment in `Container._prepare_children` / `add_child`)
  and wipe the computed column widths — now guarded by an identity check; (2)
  `build_table` is idempotent (skips the rebuild when its structural inputs are
  unchanged).
- **Style everything by layering the cascade tree**, not flat knobs. Edit the defaults
  in `common/theme.yaml` (`Table[style_class=topology-table]` and its nested
  `TableCell` / `TableRow` / `TableRow[style_class=table-header-row]` /
  `TableCell[style_class=table-header-cell]` rules), or push a per-figure delta into the
  Figure's **`theme_overrides`** attribute (deep-merged onto the theme at render,
  overrides win — a real attribute, no `!define` var):

  ```yaml
  # dashed rows + rounded corners + a tinted header band, for one job:
  figure: !PaperFigure
    children: [ ... ]
    theme_overrides:
      "Table[style_class=topology-table]":
        style.corner_radius: 0.14
        TableRow: { style.border_style: dashed }
        "TableRow[style_class=table-header-row]": { style.background_color: "#e9eef2" }
  ```

  (`theme_overrides` is a `jeanplot.Figure` field merged onto `theme` via
  `merge_jstyle_rules` at render. It's a skeleton knob (`!set_default theme_overrides`),
  so a figure layers a delta with a plain `!define theme_overrides: {...}` or
  `++theme_overrides='{...}'` — and every shared `plot/jobs/*` entry threads it to its
  `!PaperFigure`.)

  | want to tune | where |
  |---|---|
  | frame / rounded corners | `Table[style_class=topology-table]` → `style.border_*` / `style.corner_radius` |
  | column-separator lines | nested `TableCell` → `style.border_color` / `style.border_width` / `style.border_style` |
  | row-separator lines (dashed) | nested `TableRow` → `style.border_*` (`border_style: dashed`) |
  | header band + underline + text | `TableRow[style_class=table-header-row]` (band) + `TableCell[style_class=table-header-cell]` (verticals + nested `ConstantTextPanel` weight/size/color) |
  | cell padding / top-align | nested `TableCell` → `style.padding` / `style.align_items` |
  | column width | `_COLUMN_WIDTHS` in `plot_modes.yaml` (inches or `auto`), per-kind (structural, not chrome) |
  | row height | `row_height` (mode-derived in `plot_modes.yaml`; `++row_height=2.6`) |
  | column labels | `_COLUMN_LABELS` in `plot_modes.yaml` (or `++_COLUMN_LABELS='{ground_truth: Measured}'`) |
  | badge color + size | `theme.yaml` `MetricBadgePanel[…]` (see **Metric badges**) |

## Notes

- `!PaperModel` resolves model slugs against `../models/`: `designer` →
  `models/designer.pickle`; everything else → `models/generalization/<slug>.bestmodel.pickle`.
- `--xlims/ --ylims/ --zlims/ --vlims` are auto-exposed as CLI flags by
  the `!set_default` mapping form in `skeleton.yaml`.
- Mode `--mode/-M` swaps the panel set; `++panels='[ground_truth]'` is
  the escape hatch when no mode bundle fits.
