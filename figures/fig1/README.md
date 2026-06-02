# `figures/fig1/` — building blocks of neuromorphic computation

Fig 1 is a multi-panel figure (paper panels **a**–**g**). The data-plotted
panels are rendered here; panels **a** (primitives table), **b**/**c**
(single-neuron schematics + molecular zoom) and **g** (composition schematic)
are hand-drawn / assembled, with circuit renders sourced from the
`_network_view*` helpers below.

| Entry point | Manuscript role |
|---|---|
| `uorf_titration.yaml` | **d** (left) — uORF weight tunability: marker-vs-output density, one subplot per uORF count |
| `ratio_sweep.yaml` | **d** (right) — co-transfection-ratio weight tunability: one subplot per ratio |
| `addition.yaml` | **e** — additive-hub linearity: two co-expressed output TUs, dose-response + slices vs $X_1 + X_2$ |
| `ern_nonlinear.yaml` | **f** — ERN node response: value heatmap + gradient/sensitivity + 1D slice column + per-slice linearity references |

## Running

```bash
# d — weight tunability (one subplot per member)
jeanplot +figures/fig1/uorf_titration.yaml            # ++members='[0x, 1x, 4x, 8x]'
jeanplot +figures/fig1/ratio_sweep.yaml               # ++members='[2, 10, 50]'

# e — additive-hub linearity
jeanplot +figures/fig1/addition.yaml                  # ++gradient_method=finite_diff

# f — ERN non-linearity, main (Pgu) + 2 SI (CasE, Csy4)
jeanplot +figures/fig1/ern_nonlinear.yaml ++ern=pgu   # main
jeanplot +figures/fig1/ern_nonlinear.yaml ++ern=case  # SI
jeanplot +figures/fig1/ern_nonlinear.yaml ++ern=csy4  # SI
```

`addition.yaml` / `ern_nonlinear.yaml` share the same layout (heatmap |
gradient | combined x+y slice column, plus an optional per-slice linearity
bottom row). Common knobs: `++positive_uorfs=...`, `++with_bottom_row=false`,
`++gradient_method=finite_diff`.

## Building blocks

| File | Role |
|---|---|
| `_slice_figure.yaml` | Shared layout for `addition` / `ern_nonlinear`: circuit + heatmap + gradient + slice column (+ optional linearity bottom row). Dataset chosen via `data_substrate` (`common/data/matrix.yaml` vs `two_tu_addition.yaml`). |
| `_family_figure.yaml` | Shared layout for `uorf_titration` / `ratio_sweep`: one 2D marker-vs-output density subplot per token, in a row. Entries pin experiment + recipe/label templates. |
| `_network_view.yaml` | Isolated circuit/diagram render against the matrix data (`!PaperNetworkView`; `++mode=circuit\|diagram\|both`). Source for the schematic circuit views. |
| `_network_view_recipe.yaml` | Same render but selecting a single DB recipe (experiment + recipe suffix + FINAL calibration). |
