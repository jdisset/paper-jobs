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
```

> **Lower vlim unpinned (2026-09-15).** `diag_vlims` was `[0, 0.48]`; the pinned lower bound put
> the 1D y-axis floor a decade below where the data bottoms out, wasting a whole decade of the
> slice column and the linearity row. Now `[null, 0.48]`; all four renders in `out/` regenerated.
>
> **This does NOT change the 2D heatmaps, and never could.** `diag_vlims` feeds only
> `SlicePanel` and `PaperSlicePanel`; `!PaperValueHeatmap` takes `vlims` from
> `common/skeleton.yaml`, whose default is already `[null, null]`. Verified by rendering both
> ways: the heatmap crops are byte-identical (mean abs pixel diff 0.0).
>
> **The heatmap floor is the DATA, not the scaling.** Pushing the auto-scale all the way to the
> true minimum (`++vlim_quantiles='[0.0, 0.98]'`) also changes essentially nothing (mean abs
> pixel diff 0.23/255 on Pgu), because the 2% quantile already sits at the data minimum. The Pgu
> surface has no flat floor at all: repression is shallow and graded, so the low region is a
> ramp. A CasE node saturates to a hard plateau and therefore renders white. **If two panels'
> floors look different, that is a real difference between a weak and a strong ERN.** Making
> them *look* alike means pinning both to shared explicit `vlims`, not unpinning.

> **Panel c of the assembled Fig 1 plots Pgu, not CasE.** Its schematic says CasE (twice: the
> `CasE RS` output TU and the `1w uORF -> CasE` box) but the plotted surface is `++ern=pgu`:
> only the Pgu member of this job has `mMaroon1` on X1 (CasE and Csy4 use `mKate`), and the
> artwork's gradient inset matches `ern_nonlinear_pgu_1w` arrow for arrow. Unresolved as of
> 2026-09-15 — either swap the artwork to the CasE render, or relabel the schematic to Pgu and
> move CasE into the SI in its place.

`addition.yaml` / `ern_nonlinear.yaml` share the same layout (heatmap |
gradient | combined x+y slice column, plus an optional per-slice linearity
bottom row). Common knobs: `++positive_uorfs=...`, `++with_bottom_row=false`,
`++gradient_method=finite_diff`.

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
