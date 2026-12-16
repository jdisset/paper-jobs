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
| `promoter_sweep.yaml` | the third weight knob, promoter strength: a promoter x cell-line grid, every panel against a fixed hEF1a reference (2026-07-12 panel; candidate for **d** or SI) |
| `addition.yaml` | **e** — additive-hub linearity: two co-expressed output TUs, dose-response + slices vs $X_1 + X_2$ |
| `ern_nonlinear.yaml` | **f** — ERN node response: value heatmap + gradient/sensitivity + 1D slice column + per-slice linearity references |

## Running

```bash
# d — weight tunability (one subplot per member)
jeanplot +figures/fig1/uorf_titration.yaml            # ++members='[0x, 1x, 4x, 8x]'
jeanplot +figures/fig1/ratio_sweep.yaml               # ++members='[2, 10, 50]'
jeanplot +figures/fig1/promoter_sweep.yaml           # 3 promoters x 3 cell lines
jeanplot +figures/fig1/promoter_sweep.yaml ++lines='[H]'          # one row, fig1-family layout

# e — additive-hub linearity
jeanplot +figures/fig1/addition.yaml                  # ++gradient_method=finite_diff

# f — ERN non-linearity, main (Pgu) + 2 SI (CasE, Csy4)
jeanplot +figures/fig1/ern_nonlinear.yaml ++ern=pgu   # main
jeanplot +figures/fig1/ern_nonlinear.yaml ++ern=case  # SI
jeanplot +figures/fig1/ern_nonlinear.yaml ++ern=csy4  # SI
jeanplot +figures/fig1/ern_nonlinear.yaml ++ern=pgu ++bottom_slice_axis=y   # vertical slices -> *_vertical.pdf
```

> **Heatmap colour floor set to 0.05 (2026-09-15).** `_slice_figure.yaml` now carries
> `!set_default vlims: [0.05, null]`, placed BEFORE the skeleton include so it wins over the
> skeleton's `[null, null]`. Upper bound stays auto. Verified by instrumenting
> `jeanplot.plots.smooth_kernel._resolve_vlims`: the value heatmap now takes
> `incoming=(0.05, None) -> resolved=(0.05, 0.392)`.
>
> Why: left to auto-scale, the floor resolves to the 2% quantile (~0.034 latent), which leaves
> the basal-floor region as a faint grey ramp rather than clean white, and made panel c read as
> having a *different* floor from the single-node panels beside it in the assembled figure.
>
> **Two traps here, both of which cost time.** (1) `vlim_quantiles` is a no-op once `vlims[0]`
> is non-None — `_resolve_vlims` only fills a bound that is `None` — so a render that ignores
> `++vlim_quantiles` is evidence the bound is already set, not evidence it is auto. (2) The
> `(0, 2.5)` pin you see in a trace is `grad_vlims` on the GRADIENT panel, not the value heatmap.
> Do not infer the heatmap's range from it. `diag_vlims` is a third, separate knob and drives
> only the 1D slice column and the linearity row; it was `[0, 0.48]` and is now `[null, 0.48]`,
> which reclaims a wasted decade there but leaves the heatmaps byte-identical.

> **Panel c of the assembled Fig 1 plots Pgu, not CasE.** Its schematic says CasE (twice: the
> `CasE RS` output TU and the `1w uORF -> CasE` box) but the plotted surface is `++ern=pgu`:
> only the Pgu member of this job has `mMaroon1` on X1 (CasE and Csy4 use `mKate`), and the
> artwork's gradient inset matches `ern_nonlinear_pgu_1w` arrow for arrow. Unresolved as of
> 2026-09-15 — either swap the artwork to the CasE render, or relabel the schematic to Pgu and
> move CasE into the SI in its place.

`addition.yaml` / `ern_nonlinear.yaml` share the same layout (heatmap |
gradient | combined x+y slice column, plus an optional per-slice linearity
bottom row). Common knobs: `++positive_uorfs=...`, `++with_bottom_row=false`,
`++gradient_method=finite_diff`, `++bottom_slice_axis=y`.

`bottom_slice_axis` picks which slice bundle the bottom row expands: `x` (default) holds X2
fixed and plots the output vs X1, i.e. horizontal lines through the heatmap; `y` holds X1
fixed and plots the output vs X2, i.e. vertical lines, using the `y` slice values and the
green palette of the slice column. In `ern_nonlinear` the `y` form writes to
`ern_nonlinear_<ern>_<uorfs>_vertical.pdf`, so it never overwrites the default.

## Building blocks

| File | Role |
|---|---|
| `_slice_figure.yaml` | Shared layout for `addition` / `ern_nonlinear`: circuit + heatmap + gradient + slice column (+ optional linearity bottom row). Dataset chosen via `data_substrate` (`common/data/matrix.yaml` vs `two_tu_addition.yaml`). |
| `_family_figure.yaml` | Shared layout for `uorf_titration` / `ratio_sweep` / `promoter_sweep`: a grid of 2D marker-vs-output density subplots, one COLUMN per token and one ROW per `family_groups` entry (default: a single anonymous row). Entries pin experiment + recipe/label templates. Every subplot's data box is `panel_width` x `panel_height` (1 x 1 in), so a promoter row reads at the same scale as the uORF / ratio rows; the row-label `ConstantTextPanel` carries an explicit `axes_size` because the `PlotPanel` default (2.5 x 2 in) would otherwise set the row height and stretch the subplots vertically. |
| `make_hef1a_control.py` | Would calibrate the panel's `ALL` control into a plottable parquet, for an hEF1a x hEF1a column. Currently blocked, and tautological anyway; see below. |
| `_network_view.yaml` | Isolated circuit/diagram render against the matrix data (`!PaperNetworkView`; `++mode=circuit\|diagram\|both`). Source for the schematic circuit views. |
| `_network_view_recipe.yaml` | Same render but selecting a single DB recipe (experiment + recipe suffix + FINAL calibration). |

## The three weight knobs

`uorf_titration`, `ratio_sweep` and `promoter_sweep` are the same figure over the three ways a
weight is set in a circuit: translation (uORFs), copy number (transfection ratio), and
transcription (promoter). They are meant to be read side by side, and share axes, cmap and
panel size by construction (all three are thin layers on `_family_figure.yaml`).

`promoter_sweep` differs from its two siblings in one respect that has to be stated wherever
the figure is used: **its members do not share a reporter.** A promoter is only visible through
whatever fluorophore it drives, and the 2026-07-12 panel gives each one a different one:

| Promoter | Recipe stem | Reporter (y) |
|---|---|---|
| CAG | `CAG_mMaroon1` | mMaroon1 |
| hPGK | `hPGK_mNG` | mNeonGreen |
| UbC | `UbC_mKO2` | mKO2 |

(SSOT: `data/promoters/reporter_pairs.yaml`.) hEF1a has no panel because it **is** the x axis:
eBFP2 is hEF1a-driven in all three members, which is what makes the panels comparable at all.
Every panel therefore gets its own y label (`family_ylabel_every`), since a single shared one
would name only the first member's channel.

The consequence is that promoter and reporter are confounded, with **no internal control**.
Nothing in this panel measures hEF1a against hEF1a through two different fluorophores, so the
figure supports "CAG > hPGK > UbC against a common hEF1a reference" and not a calibrated
strength per promoter. The ordering does agree with what the promoter-aware model recovers
from its `tc_rate` code book (CAG 1.18 > hEF1a 1.00 > hPGK 0.63 > UbC 0.44;
`special_study/promoters/transcription_by_line.yaml`), which is a model-free check on it.

> **The `hPGK` label was contested by the parts-db, and this figure was right (fixed
> 2026-08-24).** `hPGK_mNG` pointed at `L1.ST1-2_mNeonGreen`, whose record says hEF1a. It is
> a different plasmid, now in the parts-db as `L1.ST1-2_hPGK_mNeonGreen`, so model-based
> plots and this figure's sample-name label finally agree. See `data/promoters/README.md`.

## Why there is no hEF1a column

There is exactly one hEF1a x hEF1a co-transfection in this experiment: its `ALL` calibration
control, which is eBFP2 + mNeonGreen + mMaroon1 + mKO2 all hEF1a-driven, 0.25 each, the same
well layout as `All_Promoters`. It is tempting as a fourth column and it is a trap:

**It is the sample the calibration is fit on.** `ProteinMapping` (`calibrie/proteinmapping.py`)
takes the control events where every protein is present, i.e. this well, and fits a spline per
protein onto the reference protein (eBFP2 here). After calibration that control lies on the
diagonal *by construction*. Plotting it as a control would show the reader the calibration's
own fit and nothing else. The diagnostic `04_protmap_mapping_to_ref_protein.pdf` in the
experiment's calibrated dir is that fit, drawn in raw units.

What is not tautological is its **spread**: the width of the cloud around that diagonal is a
genuine same-promoter noise floor, and it would be a fair thing to show as long as the slope
is labelled as the reference rather than a measurement.

It is also, right now, not obtainable. Controls are not written to the calibrated output dir,
so producing one means rebuilding the pipeline and applying it to that one file, which is what
`make_hef1a_control.py` does. It **fails**: the experiment's `calibration/final.yaml` includes
`$CALIBRATION_TEMPLATE_DIR/KochFortessa/final-2.yaml`, which exists on neither this machine nor
roy. That template is missing for the calibration as a whole, not just for this control, so
this experiment currently cannot be recalibrated from source at all. The script asserts on it
with that message rather than dying inside dracon.

Deliberately not worked around: substituting a similar controls template (e.g.
`KochFortessa/4color_controls.yaml`) would produce a different pipeline, hence a different
namehash, hence a control calibrated differently from the samples it is meant to be compared
against. That is worse than having no control column.
