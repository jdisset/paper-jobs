# `figures/fig3/` — uORF tuning matrix (single-node)

Per-ERN matrix entry points. All variants compose against
`_matrix_base.yaml` (single-source body) and only differ in which ERN
(Pgu / CasE / Csy4), which model, and which cell-rendering mode are
pinned.

## Main panels — 9×9 heatmap per cell (default)

| Entry point | ERN |
|---|---|
| `matrix_pgu.yaml` | Pgu |
| `matrix_case.yaml` | CasE |
| `matrix_csy4.yaml` | Csy4 |
| `matrix_pgu_MANUAL.yaml` | Pgu, custom annotated cells |
| `matrix_pgu_withoutRMSE.yaml` | Pgu, hide per-cell RMSE |
| `uorfmatrix.yaml` | Pick ERN via `++ern_name=Pgu\|CasE\|Csy4` (legacy direct path; uses uorfmatrix-specific data loader) |

## SI panels — 1D slice overlays per cell

Each cell shows two x-axis slices (held at `slice_x_held_raw` y-values,
`bc_reds` palette) overlaid with two y-axis slices (held at
`slice_y_held_raw` x-values, `bc_greens` palette). Cross-section view
of the same underlying response surface, mirroring the older
`cascades_1D_multi` figure style.

| Entry point | ERN |
|---|---|
| `matrix_pgu_slices.yaml` | Pgu |
| `matrix_case_slices.yaml` | CasE |
| `matrix_csy4_slices.yaml` | Csy4 |
| `matrix_slices.yaml` | Pick ERN via `++ern_name=Pgu\|CasE\|Csy4` (uses `_matrix_slices` preset; same data pipeline as the heatmap variants) |

## Building blocks

| File | Role |
|---|---|
| `_matrix_base.yaml` | Shared body: data pipeline (`!matrix_predict`), default annotations, single `!UORFMatrixPanel` figure. Exposes `cell_kind` (heatmap/slices) and the full slice-knob surface as CLI flags. |
| `_matrix_slices.yaml` | Slice-mode preset: pins `cell_kind=slices`, default held values, knn radius, hides per-cell RMSE; layers `_matrix_base` underneath. |

The new cell-rendering machinery lives on `UORFMatrixFigure` /
`UORFMatrixPanel` (single building block, two cell modes). Override
slice held values, colormaps, xlims, vlims, knn params from CLI or
call-site `!set_default`s without forking the panel.

## Knobs shared by every variant

- `++mode=prediction` (default, requires `++model_path=PATH`) or
  `++mode=data` (raw experimental matrix, no model needed). Both modes
  share the data pipeline (`!matrix_predict`), the cell renderer, and
  the layout.
- `slice_xlims` / `slice_vlims` default to `null` -> auto-scaled to the
  union range across every cell, so axis bounds are comparable matrix-
  wide. Override with a 2-elem list to pin (per-entry `null` falls back
  to the auto value).
