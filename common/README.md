# `paper-jobs/common/` — paper-wide vocab, skeleton, theme

Shared building blocks every figure / plot job pulls in. Each file is a
single-responsibility SSOT; entry yamls compose them via
`<<(<): !include` (propagating) or `!include file:...@selector`.

## What's in here

| File | Role |
|---|---|
| `vocab.yaml` | `!import` block — jeanplot panels, biocomptools datasources / figuremakers, numpy, matplotlib. Defines `!PaperModel` and `!path_stem` (basename-without-ext helper). Pull in by itself for headless / non-figure jobs. |
| **Embedding-space panels** | `!PartEmbeddingPanel` and `!ContextEmbeddingPanel` (in `vocab.yaml`'s import block) draw a model's learned code books as labelled 2-D scatters, sharing one `draw_embedding_2d` (`toollib/figuremakers/innernodes.py`) with the uORF / ERN scatters inside `!InnerNodesPanel`. They differ only in where rows and labels come from: **parts** live in `shared/quantization/values/<rate>` with labels from the compute config's `quantization_names` (`tc_rate` = promoters, `tl_rate` = uORFs, `affinity` = ERNs); **context** lives in `shared/context/<var>/codebook_means` with labels from `metadata["context_values"]`. Both assert label/row agreement and `dim >= 2`, so a mislabelled space fails loudly instead of drawing plausible nonsense. Needs `rate_dim`/`embedding_dim` = 2 at TRAIN time — a 1-D code book has no space to plot. Worked example: `special_study/promoters/transcription_by_line.yaml`. |
| **`!InnerNodesPanel` `rows`** | Subset of row kinds to draw (`ern` / `ern_1d` / `fwd` / `inv`), in `compute_rows` order; `None` = all. The ERN and inverse rows are the bulk of the figure, so a per-cell-line stack that only cares about transcription asks for `rows: [fwd]` and gives that row the whole panel — `transcription_by_line.yaml` went from a 30x131 in / 140 s page to 30x38 in / 19 s with LARGER sub-axes. Unknown kinds assert. Row suptitles carry the panel's `cell_type` when set (`_row_title`), because the panel's own `title` never reaches the page — `carve_bbox` turns the host axis off, so a 3-line stack would otherwise render three rows all labelled "Forward Nodes". |
| **`!InnerNodesPanel` sizing** | The panel's `min_dimensions` sizes its **internal grid**, not just the page: it stacks ~6 rows (ERN 2-D, ERN 1-D, forward, inverse) and the forward row packs up to 8 sub-axes across the width. Rows are allocated height in proportion to what they can use — nearly every sub-axis is square (`aspect="equal"` or `set_box_aspect(1)`), so a row of `n` panels wants height ≈ width/n, clamped to n∈[3,5] (`_row_cols` in `figuremakers/innernodes.py`). An equal split starved the 3-panel ERN rows and over-fed the 8-panel forward row. Each row also reserves `ROW_TITLE_FRAC` of its height for its own suptitle via `BBoxSubFig.reserve_top` — `suptitle` writes at the bbox top while `subplots` fills to it, so without the reserve the title lands on the row ABOVE. Practical floor: ~30 x 40 in for the 6-row case (`figures/fig5/innernodes.yaml` `panel_width`/`panel_height`, `transcription_by_line.yaml` `panel_width`/`row_height`). Below that, sub-axes fall under ~2.5 in and titles collide with neighbouring tick labels. |
| **`!InnerNodesPanel` + `cell_type`** | The panel now takes a `cell_type`, stamped onto its probe recipes so every curve is conditioned on that line's context row; one panel per line gives the per-cell-line comparison. It also threads a `context_vector` into every node apply — **without that the panel crashed on any context-trained model** (shared MLPs sized `base + total_context_dim` receiving `base` inputs → `AssertionError: In NN/fwd_tc/inner/l0: (6, 48) != (4, 48)`). It only ever worked because `models/generalization/*` are context-free. A multi-promoter model additionally gets a per-promoter transcription strip (`_build_transcription`, the twin of `_build_translation`); single-promoter models are unchanged. |
| `pipelines.yaml` | `!paper_data`, `!paper_predict`, `!matrix_predict`, `!load_paper_dataset`, `!load_recipe_dataset` (by xp+recipe, latest calibration), `!load_figure_dataset` (file OR xp+recipe), `!network_plot_data`, `!opt_list` (from `biocomptools.jeanplot_panels.pipelines`). |
| `panels.yaml` | Paper-domain panel aliases: `!PaperFigure`, `!PaperCircuit`, `!PaperSurface2D`, `!PaperCube3D`, `!PaperUORFMatrix`, `!PaperValueHeatmap`, `!PaperSliceColumn`, `!PaperSlicePanel`, plus the dataset-row workhorses `!PaperSurface` (legacy single dim-auto surface via `auto_panel`; used by non-table modes), **`!PaperDataBlock`** (the per-topology TABLE view: a fixed 2:1 two-sub-view block, SSOT for experimental AND prediction — see **Data block** below), `!PaperMVP`, `!PaperBlurb`, `!PaperSliceGrid`, **`!PaperCubeSlice`** (the CUBE holding exactly ONE slice plane — `PaperCube3D` with a single `zslices` entry; the single-frame primitive behind a cube sweep. Box, axes and value scale are cascade-owned so they are identical across frames and only the plane travels, and the plane is marker-axis aligned like `!PaperDataBlock`. A lone plane needs the opposite face styling from a stack — unclipped and opaque, one colorbar not two — so it carries `style_class: [cube-slice]` and the `CubeStackPanel[style_class=cube-slice]` rule in theme.yaml undoes the stack's otsu clip / low opacity / inset bar. Its z param is `zlevel`, NOT `zvalue`/`zslice`/`zslices`, because a `!fn` param whose name also exists in the enclosing scope loses to that ambient value and the caller's kwarg is silently dropped — which is exactly why `!PaperSliceGrid` ignores a passed `slice_grid`/`slice_zvalues`, `common/slice_grid.yaml` defining both), the per-topology metric chrome `!PaperBadge` / `!PaperCellTag` (round cell-type chip) / `!PaperCaption` / `!PaperRule` / `!PaperMetricCell`, and the table composer `!PaperTopologyTable` (see **Metric badges** + **Topology table** below). Extras flow through `__extras__`. `!PaperCircuit` also owns two schematic-detail toggles, both **off by default** because both would add noise to every pre-2026-07 figure: **`show_promoter_labels`** layers `Promoter > Text > show` onto the genetic-schematic jstyle cascade (hidden default in `biocomptools/configs/themes/genetic_schematic.yaml`) — every older recipe is hEF1a-only, so naming the promoter says nothing; **`show_marker_tus`** maps to `CircuitPanel.hide_marker_tus` and draws the co-transfection marker TUs in full instead of collapsing them to the cotx-group chip — a marker cassette is normally identical across circuits. Both are turned on for the 2026-07-12 promoter panel (`data/promoters/`), where the marker's promoter IS the experiment. `!PaperFigure` sets the base `theme` (theme.yaml@rules) and exposes a `theme_overrides` attribute for per-figure jstyle deltas. Per-surface tuning (vlims, …) is a **cascade rule keyed on the surface `id`** (`prediction` / `experimental`), not a panel knob — see the theming table below. |
| `skeleton.yaml` | The standard figure prelude. Pulls vocab + pipelines + metrics + panels, sets `output_dir`, `xlims/ylims/zlims/vlims`, `mode`, `_rescaler`, `_shared_smooth_grid`. **Most figures start here.** |
| `metrics.yaml` | SSOT `grid_metrics` mapping: the grid + smoothing settings behind the smoothed-surface metrics (model gRMSE = `grid_rmse(yhat_mean, gt_mean)`; rep gRMSE per replicate pair). Pulled by `skeleton.yaml`; the prediction jobs pass it to `build_prediction_pipeline(gridstats_params=…)` (model side) and `dataset_row.yaml` passes it to `rep_grmse_for` (replicate side), so both land on one ruler. Mirrors `biocomp.metric_utils.DEFAULT_GRIDSTATS_PARAMS`. |
| `slice_grid.yaml` | SSOT for the 3D slice/cube **structural** knobs (`slice_grid`, `slice_zrange`, `stack_*`, `cube_frac_w`) + the single `_slice_grid_kwargs` bundle the `dataset_row.yaml` template feeds to `!PaperSurface` as `grid_kwargs`. Axis lims are **not** in the bundle (cascade-owned). Pulls skeleton. Included **in place of** skeleton by `dataset.yaml` / `circuit_data.yaml` / the arpe19_cho study. |
| `plot_modes.yaml` | `--mode` knob mapping (`full / compact / prediction / data / bare_data / slices / mvp / table / gallery / bare`) to a panel list. `compact` = `[circuit, ground_truth, prediction, mvp_row]` (the clean fig4 default); `table`/`gallery` = `[diagram, circuit, prediction, experimental]` with `with_badges` auto-on (the per-topology row/table). Also SSOT for `layout` / `row_height` (mode-derived) and the **topology-table column vocabulary** — `_COLUMN_ORDER` (canonical column order, MUST match `dataset_row.yaml`'s cell-emission order; `grmse_matrix` is last), `_COLUMN_LABELS` (header text per kind), `_COLUMN_WIDTHS` (inches or `auto`), which derive `_table_columns` / `_table_headers` / `_table_widths` for `dataset_table.yaml`. **Table-view knobs live here too** (toggle via `++name=…` like `with_badges`): `aggregate_experiments` (default `true` — pool the replicate runs PER CELL LINE into one Experimental surface each, so a single line = one block and a cross-line recipe = a grid of per-line aggregate blocks; `++aggregate_experiments=false` = one block per replicate); `experimental_width_ratio` (default `1.75` — the multi-block Experimental column width vs the Prediction block); `held_out` (null=AUTO via a structural training-set check, never lies | `true` | `false` — gates the Prediction caption's held-out line); and `with_matrix` (default on for table/gallery — append the `grmse_matrix` last column, a per-recipe LOWER-triangular gRMSE distance matrix over {the row's prediction model + `matrix_models`, default just the full model, deduped} ∪ replicates, each entity a uniform CIRCLE on its diagonal cell split horizontally into a label (top) + value (bottom) half: green `[pred / model]`, full model reads `full`; peach `[line / #n]`, the matrix sized naturally so it centres in its row; `matrix_predict_on` = `uniform` (lattice in the bound limits, default) | `experiment` (composite), `matrix_uniform_n` / `matrix_models_dir` / `matrix_max_evals` tune it; fixed `bc_reds [0,0.4]` scale via the `GRMSEMatrixPanel` theme rule). All metrics + provenance are saved INTO the PDF metadata (`metadata:` on the figure + each Prediction caption's `metric_record`). Used by entry-point plot jobs. |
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
  extra_exts: []            # PDF only
```

The twins are emitted via the jeanplot `Figure.also_save_exts` field, which derives each
sibling from the FINAL `output_path` at save time (same dir + stem, swapped suffix). So the
svg always lands next to the pdf even when a caller overrides `output_dir` through `__extras__`
(e.g. `dataset_table.yaml`'s per-model-signature subdir) — a pre-built `extra_output_paths`
would instead split off into the un-overridden global dir.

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

The per-circuit view in the topology table is a **`!PaperDataBlock`** — a jeanplot
`DataBlockPanel` chosen by data dim, so a row of mixed-dimension circuits reads consistently
and the **same primitive renders experimental data AND the model prediction**. By default
(`block_secondary_view: false`, the paper SSOT) 1D/2D cells show **just the value plot**; set
it true for the paired 2:1 analysis block:

| dim | value view (default) | + secondary view (`block_secondary_view: true`) |
|---|---|---|
| 1D | smooth curve (+std band) | 2D density histogram of (x, y) |
| 2D | smooth value heatmap | gradient-magnitude heatmap + gradient field (quiver) |
| 3D | data cube + z-slice grid | (same — `secondary_view` is a no-op for 3D) |

The single 1D/2D value block is **square** (`block_single_aspect`, default 1.0); the paired
1D/2D twin and the 3D cube+grid are `block_aspect` (default 2.9) wide. The **3D** cell is a
cube + a **2×2 grid of z-slices** (`block_slice_grid`, default `[2, 2]`) at z linspaced over
`block_slice_zrange` (default `[0.05, 0.5]`, **latent**), each slice carrying its **own
colorbar to the right** (`block_slice_colorbar`, default true; independent per-slice value
scale). `block_cube_frac_w` (default 0.46) sets the cube's share of the block width.

**Canonical marker axes.** Every block's input columns are reordered to a fixed marker layout
(`marker_axes`) — **eBFP2 = x, mKO2 = y, mMaroon1 = z** (the 3rd/sliced axis when 3D), any
other reporter after — so the same circuit measured in different cell lines (with different
native input orders) renders axis-for-axis consistent. Display-only; the gRMSE metrics align
independently. Applied in `PaperDataBlock` (prediction) and `build_experimental_blocks` (each
replicate).

The block **pins its own size** (`min == max == aspect·h × h`) and flex-fills its sub-view(s),
so it never overflows its cell — that, plus the table's auto columns, is what makes the
table robust (no schematic/slice-grid spilling into neighbors). **Structural** knobs are job
knobs (read at construction, so NOT cascade-reachable — they build the child panels before
the cascade runs): `block_aspect` / `block_single_aspect` / `block_secondary_view` /
`block_gap` / `block_cube_frac_w` (relative cube/grid size) / `block_slice_grid` (grid R×C
count) / `block_slice_zrange` (latent z range) / `block_slice_colorbar` (per-slice colorbar) /
`block_stack_n_slices` (slices inside the cube) / `block_cube_grid_gap` (cube↔grid spacing) /
`block_show_colorbar` — all skeleton `!set_default`s, override with `--block-…` or `++`. Every
*draw-time visual* knob is the theme cascade: sub-view margins / axis-label padding / cmaps
under `DataBlockPanel` (`DataBlockPanel SmoothPanel2D: { cmap: bc_reds }`), and for the 3D cube
the **`CubeStackPanel`** rule carries `xaxis_labelpad` / `yaxis_labelpad` / `zaxis_labelpad`
(cube↔label distance) + `slice_opacity` (translucency of the in-cube slices). theme.yaml's
`CubeStackPanel` block documents the construction-vs-draw split inline.

**Diagram title.** The Network-diagram cell shows the circuit's descriptive title above it
(e.g. "dual region CasE+PgU"), read from `recipe.metadata.short_name` via `network_title_for`
(propagated onto the built network's metadata, like `cell_type`). A long name with a
parenthetical detail breaks onto a second line before the `(`. Recipes without a `short_name`
get no title. Font/wrap is the theme cascade `NetworkDiagramPanel: title_kwargs`.

**Data-ID tag.** The Network-diagram cell also draws a short data ID **centred under its
title** (`<cat><nodes><inputs>-<circuit>/<readout>[.<repeat>]`, e.g. `S12-K7Q/NG`) — a stable, anonymizing,
bidirectional reference for the row's `(network, datafile)` pair. Per row, `id_tag_for(plot_data,
id_tags_csv)` looks it up by `(network_name, datafile_path)` in the lookup CSV and passes it to
`NetworkDiagramPanel.tag_id`. The `id_tags_csv` knob (`dataset_row.yaml`) defaults to
`data/idtags/idtags_lookup.csv`; a missing file or unmatched pair just omits the tag (set null to
disable). Generate/refresh the CSV + registry with `python -m biocomptools.toollib.idtags_db`
(scheme + columns: `biocomp-doc/structure/biocomptools/idtags.md`).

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
- `block_grmse` — the model vs **one** replicate; floats above each Experimental block. Each
  block also carries its **own cell-type chip** (`TagBadgePanel[kind=cell_type_block]`, bottom)
  so a cross-line cell is labelled block-by-block (HEK293 / ARPE19 / CHO); the outer
  Experimental cell drops its single chip there.
- `rep_grmse` — cross-replicate biological reproducibility (`rep_grmse_for`, ≥2 reps);
  top-middle of the **Experimental data** cell. Surfaces are **protein-column-aligned** and
  only same-reporter-set, different-experiment pairs are pooled, so this is correct across
  cell lines too (see the cross-line table below).
- A 2-line **caption** floats below each cell's content (`prediction_caption` / `experiment_caption`
  → `metric-caption`): model provenance + a held-out line (gated by `held_out`: "(data not seen during
  training)" / "(the model was trained on this data)") on Prediction; replicate count + total points
  on Experimental. The Prediction caption also carries the per-recipe `metric_record` (every metric)
  into the PDF metadata.

**`!PaperMetricCell { content, badges, tag, caption, cell_class }`** wraps a data block (or
a row of blocks): `content` is the cell's sole layout child; `badges` (list of `{kind,
value}`), `tag` (cell-type chip), and `caption` are floating overlays. `cell_class` is the
selector the floats anchor to — `metric-cell` (the outer cell, with reserved top + bottom
badge bands) or `block-cell` (a tight per-replicate block). The Experimental cell's row of
per-replicate blocks is built in Python (`build_experimental_blocks`) — a compose-time
`!each` over the runtime gts list shares one cached composition across the table rows and
would render every row's first network. (The diagram **title** has the same hazard, so it is
computed from the per-row `!each` network var, not a shared `!define`.)

**`rep_groups_file`** (a `dataset_row.yaml` / job knob) swaps which replicate grouping the
Experimental cell draws. Default = the SSOT HEK bio-replicate groups
(`data/replicates/groups_metadata.yaml`). Point it at a different grouping to show other
replicate sets — e.g. the **cross-cell-line** table
(`figures/fig5/celltype/reproducibility/crossline_table.yaml`) sets it to
`data/cell_types/repro/crossline_groups.yaml` so each row's Experimental cell shows the
circuit measured in HEK + ARPE-19 (b1 + v2) + CHO side by side, with a cross-line `rep_grmse`
pill. The **SI per-topology tables** point it at a *merged* grouping
(`SI/topology_tables/rep_groups.generated.yaml`: HEK groups, with the ~12 cross-line kernel
circuits upgraded to HEK ∪ ARPE-19 ∪ CHO) so only those rows gain per-line blocks, leaving the
rest HEK-only — no extra column.

**`prediction_anchor_line_only`** (`dataset_row.yaml` knob, default `false`) restricts the
**Prediction** cell — its support, model gRMSE pill, and caption — to the anchor row's cell line
(`plot_data`'s line, HEK for the SI), while the **Experimental** cell, rep gRMSE pill, and gRMSE
matrix still span every measured line. So a cross-line row reads "same-line (HEK) prediction by
the held-out model, data shown in every line". A no-op for single-line rows (the anchor-line
subset equals all runs); the cube contour iso-level still derives from the all-line pooled
support so the prediction cube and every experimental cube clip identically. `false` (the default,
used by the fig5 `crossline_table`) predicts over the full pooled multi-line support.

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
