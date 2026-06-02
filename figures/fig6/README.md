# `figures/fig6/` — generative design (MIT letters)

Two stages:
- **`design_mit.yaml`** — runs the design optimization (panels a/c/f). One
  parametric job for all three letters; select with `++letter=t|m|i`. Each
  letter pins its scaffold, target, schedule (epochs/replicates), and the two
  loss weights that genuinely differ between topologies (`w_simse`,
  `w_contrast`). The shared schedule + the weights identical across letters
  (`w_rmse`, `w_zncc`, `lncc_kernel`, ...) live in `tbase.yaml`.
- **`validate.yaml`** — shared measured-vs-predicted base (panels d, e). Not a
  runnable entry by itself; the three thin `validate_{i,t,m}.yaml` files each
  pin their own `recipe_file` / `data_file` / `dataset_name` (+ axis order +
  per-letter smoothing/lims deltas) and include this base. Composes on
  `common/skeleton.yaml` + `plot/jobs/dataset.yaml` like fig4's `_panel.yaml`.
  DB-free: loads recipe YAML + calibrated parquet directly via `FileSource`.

  The splat smoothing profile and the heatmap/colorbar styling are nested
  literals in `validate.yaml` (`_smooth_overrides` / `_theme_overrides`) holding
  the fig6 defaults. The smoothing profile deep-merges skeleton's `_shared_smooth_grid`;
  the styling deep-merges `common/theme.yaml`'s cascade. A per-letter file
  layers tuning as small nested deltas:
  - **smoothing**: each letter sets `_smooth_delta:` — a nested delta merged onto the base
    `smooth_params` (e.g. `k`, `radius`, `sigma_in_radius`, `rebalance_*`,
    `weight_by_densities`, `kdensity`, `density_power`) plus
    `max_centroid_offset_frac`. Unspecified smoothing keys inherit the base profile.
  - **axes / color**: `axis_order`, `xlims`, `ylims`, `vlims`, `vlim_quantiles`,
    `grid_resolution` are genuine `!set_default` knobs each letter overrides
    directly. `vlim_min_floor` / `vlim_min_range` / `paper_cmap_value` are
    consumed by `common/theme.yaml`; `bias_value` takes the z-slice (below).
  - **layout**: `panel_scale` (single dial driving `panel_width` /
    `panel_height` / per-cell widths).

  Heatmap/contour/colorbar styling (cmap, contours, opacity, image,
  colorbar size/position/ticks) lives in `validate.yaml`'s `_theme_overrides`
  literal; edit it there, or push a per-figure delta via `common/theme.yaml`'s
  `_theme_overrides` slot (deep-merged last over the paper theme cascade).

Knob notes:
- **`axis_order`** (protein names, e.g. `[eBFP2, mKO2]`) sets the recipe's
  `input_axes` — the network's native column anchor — so ground truth AND
  prediction reorder together and predictions stay correct. (Do *not* reach
  for `FileSource.input_order`: it permutes the array that feeds the model and
  silently corrupts the prediction.)
- **quantile color range**: leave `vlims` null and set `vlim_quantiles`
  (e.g. `[0.05, 0.95]`); explicit `vlims` always wins over quantiles.
- **`bias_value`** (latent 0–1) takes a **z-slice** through the collapsed third
  cotx group. A bias is just an input frozen at a value, so picking a value
  promotes that group back to a real input (`FileSource.bias_as_input`, via
  `Network.set_bias_as_input`) and renders that z-slice of **both** ground
  truth and prediction through the standard `slices` machinery. null = the
  default 2D view (group held at its fitted bias). Example:
  `++bias_value=0.45`.
- **`validate_{i,t,m}.yaml`** — thin per-letter layers over `validate.yaml`.
  Each pins its recipe/data, axis order, lims, and a nested `_smooth_delta` delta; edit
  those to persist custom settings for that letter.

| Entry point | Manuscript role |
|---|---|
| `design_mit.yaml` | Design optimization — select target with `++letter=t\|m\|i` |
| `validate.yaml` | Fig 6 d/e validation base (not runnable alone) |
| `validate_i.yaml` / `validate_t.yaml` / `validate_m.yaml` | Thin per-letter layers; spot for custom per-design settings |
| `tbase.yaml` / `start.yaml` | Shared base + scaffold-include glue (consumed by `design_mit.yaml`) |

The "M" entry renders 2D like I and T: its scaffold declares three cotx
groups (x1=mKO2, x2=eBFP2, b=mMaroon1), but the selected design collapsed
the `b` group to a fixed `fluo_bias`, so the as-built network is effectively
2D (inputs mKO2, eBFP2). mMaroon1 stays in the parquet as a measured channel
but is treated as background.

Architecture scaffolds, target SVGs, design-config presets, and shared
loggers live next door under `design/{architectures,targets,design_configs,common}/`.
Published selected runs are archived under `design/selected_runs/`.

## Run

```bash
# ~10-30 min on GPU; re-runs are stochastic
biocomp-design +figures/fig6/design_mit.yaml ++letter=i
biocomp-design +figures/fig6/design_mit.yaml ++letter=t
biocomp-design +figures/fig6/design_mit.yaml ++letter=m

# Validation against measured data — run each letter manually.
# These are jeanplot figures: use `jeanplot`, NOT `biocomp-plot`
# (biocomp-plot is the legacy figure engine and can't resolve jeanplot
# panel/Size types).
jeanplot +figures/fig6/validate_i.yaml
jeanplot +figures/fig6/validate_t.yaml
jeanplot +figures/fig6/validate_m.yaml

# Uniform-shrink one of them at the CLI:
jeanplot +figures/fig6/validate_t.yaml ++panel_scale=0.8
```

Validation outputs land under
`figures/fig6/out/<designer_signature>/pdf/<letter>/`
(override the base with `-o <dir>`).
