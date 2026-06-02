# `paper-jobs/common/` — paper-wide vocab, skeleton, theme

Shared building blocks every figure / plot job pulls in. Each file is a
single-responsibility SSOT; entry yamls compose them via
`<<(<): !include` (propagating) or `!include file:...@selector`.

## What's in here

| File | Role |
|---|---|
| `vocab.yaml` | `!import` block — jeanplot panels, biocomptools datasources / figuremakers, numpy, matplotlib. Defines `!PaperModel` and `!path_stem` (basename-without-ext helper). Pull in by itself for headless / non-figure jobs. |
| `pipelines.yaml` | `!paper_data`, `!paper_predict`, `!matrix_predict`, `!load_paper_dataset`, `!network_plot_data`, `!opt_list` (from `biocomptools.jeanplot_panels.pipelines`). |
| `panels.yaml` | Paper-domain panel aliases: `!PaperFigure`, `!PaperCircuit`, `!PaperSurface2D`, `!PaperCube3D`, `!PaperUORFMatrix`, `!PaperValueHeatmap`, `!PaperSliceColumn`, `!PaperSlicePanel`. Extras flow through `__extras__`. `!PaperFigure` **late-includes** `theme.yaml@rules` itself (not via a pre-built var), so a per-figure `!define _theme_overrides` flows through regardless of include order. |
| `skeleton.yaml` | The standard figure prelude. Pulls vocab + pipelines + panels, sets `output_dir`, `xlims/ylims/zlims/vlims`, `mode`, `_rescaler`, `_shared_smooth_grid`. **Most figures start here.** |
| `slice_grid.yaml` | SSOT for the 3D slice/cube knobs (`slice_grid`, `slice_zrange`, `stack_*`, `cube_frac_w`) + the single `_slice_grid_kwargs` bundle consumed by `build_per_network_row`. Pulls skeleton (so the bundle sees the axis lims). Included **in place of** skeleton by `dataset.yaml` / `dataset_row.yaml` / the arpe19_cho study. |
| `theme.yaml` | `!cascade:jstyle_fill` rules layered on `jeanplot:resources/themes/paper.yaml@_body` — paper-specific padding, smooth params, rescaler, etc. Deep-merges `_theme_overrides` last (per-figure hook). Late-included by `!PaperFigure`. |
| `plot_modes.yaml` | `--mode` knob mapping (`full / prediction / data / bare_data / slices / mvp / bare`) to a panel list. Used by entry-point plot jobs. |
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
| Default latent axes (`xlims/ylims/zlims`) | `common/skeleton.yaml` |
| Mode → panel list | `common/plot_modes.yaml` |

## Notes

- `!PaperModel` resolves model slugs against `../models/`: `designer` →
  `models/designer.pickle`; everything else → `models/generalization/<slug>.bestmodel.pickle`.
- `--xlims/ --ylims/ --zlims/ --vlims` are auto-exposed as CLI flags by
  the `!set_default` mapping form in `skeleton.yaml`.
- Mode `--mode/-M` swaps the panel set; `++panels='[ground_truth]'` is
  the escape hatch when no mode bundle fits.
