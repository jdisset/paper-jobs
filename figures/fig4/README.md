# `figures/fig4/` — compositional circuits

Each entry yaml renders **one** combined figure: network schematic + circuit +
ground-truth + prediction + per-network MVP (`mode=compact`, the 5-panel
default). The correct model is pinned per entry; no `++model_path=` needed on the
CLI. Mode is overridable — `++mode=full` for the busy row (adds blurb /
noise-floor), `++mode=data` for schematic + circuit + ground-truth only.

| Entry point | Subpanel | Pinned model |
|---|---|---|
| `dualRegion.yaml` | a / c+d — dual region TL-BR (rep: 2023-10-31 primary) | `models/generalization/SN.bestmodel.pickle` |
| `dualRegion_BLTR.yaml` | a / c+d — dual region BL-TR + bias | `SN` |
| `tripleRegion3D.yaml` | b / c+d — triple region 3D | `SN` |
| `tripleRegion2D.yaml` | b / c+d — triple region 2D + bias | `SN` |
| `cascades_1D.yaml` | **e / g+h — cascade panel** (1D dose-response slices) | `SMN` (default; eRMSE-best `S` is degenerate/flat — see note) |
| `cascades.yaml` | superseded compact 2D view (broken for the 3-input net) | `SMN` |
| `cascades_1D_multi.yaml` | e / g+h — cascade 1D both orderings (SI) | `SMN` |
| `cascades_1D_pred_vs_data.yaml` | cascade 1D **y-slices (mKO2)** — **prediction & measured as separate plots**; `--cascade` (csy4_pgu \| case_pgu \| pgu_case), `--replicate`, independent `--z-pred-raw`/`--z-data-raw`, `--cmap-name` (bc_blues), 2:3 aspect | `SMN` (see note) |
| `bandpass.yaml` | f / g+h — bandpass BL-TR (right, Lbl) | `SMLcLbrN` |
| `bandpass_TLBR.yaml` | f / g+h — bandpass TL-BR (left, Lbr) | `SMLcN` |

Model pins were selected systematically: for each recipe, the lowest mean-eRMSE
model among the generalization-family subsets *strictly below the recipe's
topology class* (region=M → {S,N}; cascade=Lc → {S,N,M}; bandpass-left=Lbr →
{S,N,M,Lc}; bandpass-right=Lbl → {S,N,M,Lc,Lbr}). Each panel is shown on the
biological replicate where that model predicts best; per-recipe eRMSE,
cell-noise and rep-noise are reported in SI. See the decision table in
`biocomp-devbook/claude/tmp/fig4_decision_table.md`.

**Cascade exception:** eRMSE alone is *not* a safe selector for the 1D cascade
dose-response — the eRMSE-best `S` flatlines the X1 response (fitting only the X2
baseline) for a low error but no cascade behavior. `SMN` (and `M`) recover the
downward repression; the pin is `SMN`. All fig4 model pins are well-converged
(training loss ≤1.4× the 63-model median); the one badly-converged model
(`SMLbrN`, 110× median) is excluded from candidate sets.

`cascade_info/` holds supplementary cascade-investigation YAMLs.
`sup18_tripleRegion3D_2Dplot.yaml` is the SI Fig 18 single-slice view of
the triple-region 3D set.

## Table replot (SI table system) — `table_run.yaml`

A second rendering of the same fig4 panels through the **SI per-topology table
system** (`plot/jobs/dataset_table.yaml`): each panel becomes a one-row table —
Network · Genetic circuit · Prediction · Experimental data · gRMSE matrix — with
the metric pills, cell-type chip, biological-replicate detection and gRMSE matrix
of the SI tables. One table per fig4 job.

**Model = "full minus this class"** (the SI generalization scheme), *not* the
strictly-below pins of the standalone fig4 entries: full = `SMLcLblLbrN` minus the
recipe's topology-class atom(s), so the predictor has seen every *other* class but
not the recipe's own. Region recipes (dual/triple region) are class M →
`SLcLblLbrN`; bandpass TRBL is Lbl → `SMLcLbrN`; bandpass TLBR is Lbr → `SMLcLblN`.
**The cascades are the exception**: the scheme model (full-minus-Lc = `SMLblLbrN`) is
DEGENERATE on cascades — it flatlines the response, so its prediction is completely
wrong — so the cascade tables pin `SMN` instead (the documented cascade model; still a
valid Lc-holdout, so held-out stays honest). (The gRMSE-matrix last column still carries
the full `SMLcLblLbrN` as the gold reference.) There is one table entry + selector per cascade,
all identical but for the recipe: **`cascades`** (Csy4→PgU), **`cascade_casepgu`** (CasE→PgU),
**`cascade_pgucase`** (PgU→CasE) — all in `table_run.yaml`'s `_all`.

> *Why `SMLblLbrN` flatlines (diagnosed 2026-07-02, journal
> `biocomp-doc/journal/claude/fig4_cascades/matrix_grey_and_model_01.md`):* it is NOT a training
> bug — `SMLblLbrN` predicts its own training classes (single 0.035, highpass 0.046, bandpass 0.027)
> as well as the full model. The flatline is caused by the **bandpass classes (Lbl/Lbr)** in its
> training set: bandpass circuits are strongly-repressed low-output topologies, so training on them
> biases the shared sequestron/translation modules toward repression and caps the cascade's high
> output arm. Across all no-Lc (held-out-cascade) models the split is clean: every model WITH
> bandpass flatlines the cascade (pred_max < 0.2 vs data ~0.44); every model WITHOUT bandpass
> (`SMN`, `S`, `SM`, …) keeps the high-output ceiling. `SMN` is therefore the pin (`S`/`SM` score
> better gRMSE on the 3D surface but `S` is degenerate on the 1D slice — see the 1D note above — so
> it is unsafe as a shared model). Holding out the whole Lc class costs ~3× rep-noise even at best;
> the class is genuinely un-extrapolable from the others (Lc-only fits it at 0.042).

Deltas vs the canonical `dataset_table.yaml`:
- **3D cell**: a prominent 3D cube **plus** a **horizontal strip of 7 z-slices**
  (`block_slice_grid [1, 7]`) instead of the 2×2 grid, each slice rendered like
  the table's 2D value heatmaps (per-slice colorbar kept). 3D blocks are widened +
  the cube fraction set (`block_aspect 8.5` / `block_cube_frac_w 0.30`, in each 3D
  entry file) so the cube reads co-equal and the 7 slices stay ~square; the 2D entry
  keeps the canonical block width.
- **3D cell**: every slice draws its own x/y tick labels (`block_slice_all_ticks
  true`) instead of the shared-axes grid (ticks only on the bottom row / left
  column) — each slice in the wide strip is read on its own. (New `slice_all_ticks`
  knob on jeanplot's `SmoothPanel3D` / `DataBlockPanel`, via `block_slice_all_ticks`.)
- **Replicate selection** (`experimental_replicate`, set to `best` for fig4): a single
  knob choosing what the Experimental cell shows when a recipe has ≥2 biological
  replicates — `all` (blend every repeat, one block per cell line) · `each` (one block
  per repeat) · `best` (only the repeat the model predicts best) · `<N>` (a specific
  repeat number, 1-based). In `best`/`<N>` mode the Prediction cell + model-gRMSE pill
  are computed against that one repeat, and the caption names it ("Repeat X of N"); the
  rep-gRMSE pill and the gRMSE matrix always span ALL repeats. Override per entry, e.g.
  `++experimental_replicate=all` or `++experimental_replicate=2`. (Legacy
  `aggregate_experiments`/`best_replicate_only` booleans still work; `experimental_replicate`
  overrides them. Helpers `select_replicate` / `resolve_rep_mode` in
  `biocomptools.jeanplot_panels.pipelines`, knob in `dataset_row.yaml`.)
- **Colorbar on 2D cells** (`block_show_colorbar`, default on in `skeleton.yaml`): the 1D/2D
  value heatmaps draw a colorbar (3D cubes keep their per-slice colorbars).

**Bandpass-right recipe = `BPv3_3`** (`2023-11-17_PguConstraints1_BP_DR`), the canonical
`bandpass right CasE+PgU→Csy4` representative of rep-group `014_…_dcd24ce4` (the one shown
in the SI). Its reporters render as **eBFP2 ×10 / mKO2 ×5 / mMaroon1 ×1** — per-cotx
**min-normalized** (smallest source in each co-transfection → ×1), the diagram convention,
*not* the whole-recipe ratio fraction. It has a 2nd biological replicate
(`2024-12-23_REPEATSv1-r_BGRM_BPv3_3-r`), so best-replicate + rep-gRMSE/matrix are live for
this panel. Replicate grouping is keyed by the structural forward-pass fingerprint in
`data/replicates/groups_metadata.yaml`, matched to the recipe by `recipe_name` prefix
(`replicate_info_for`) and deduped to biological reps per experiment (`_biological_runs`).

```bash
# All panels in parallel (PDF + SVG → out/tables/<stem>.{pdf,svg})
broodmon +figures/fig4/table_run.yaml --headless --output-dir <logdir>
# A subset
broodmon +figures/fig4/table_run.yaml ++select='[tripleRegion3D]' --headless --output-dir <logdir>
# One panel directly (fast iteration on its table_entries/<stem>.yaml)
jeanplot +figures/fig4/table_entries/tripleRegion3D.yaml -o figures/fig4/out/tables
```

### Per-plot fine-tuning — `table_entries/<stem>.yaml`

**Each panel's full config lives in its own `table_entries/<stem>.yaml`** — that is
where you tune a plot. A file pins: `dataset_file` (its selector), `model_path`
(full-minus-class), `input_order`, the 3D block geometry (`block_aspect`,
`block_cube_frac_w`), the **axis limits** (`xlims` / `ylims` / `zlims`), the
**slice z-range** (`block_slice_zrange`), the **colour-scale quantiles**
(`block_slice_vlim_quantiles` / `vlim_quantiles`), and a `theme_overrides` block for
the **per-cube v-threshold**, *independent* for the prediction vs data cube:

```yaml
!define theme_overrides:
  "[id=prediction] CubeStackPanel":            # the Prediction cube
    smooth_2d_params: { heatmap_params: { contours: ["otsu:0.65"] } }
  "[id=experimental] CubeStackPanel":          # the Experimental (data) cube
    smooth_2d_params: { heatmap_params: { contours: ["otsu:0.55"] } }
```

- `contours: ["otsu:X"]` is the blob clip threshold, `X ∈ [0,1]` (higher → tighter /
  smaller blob; `0.65` is the default). A plain float (`[0.2]`) sets an absolute level.
- add `vlims: [lo, hi]` under a cube to override its colour scale (`null` = auto).
- the 2D entry (`dualRegion`) has no cube — its `theme_overrides` target
  `[id=prediction] SmoothPanel2D` / `[id=experimental] SmoothPanel2D` instead.

**Slice z-range**: `!define block_slice_zrange: [lo, hi]` — the latent-z band the 7
slices span (`linspace(lo, hi, 7)`); shared by the prediction + data cubes so they
stay comparable. Narrow it to zoom into a z sub-band, widen it to cover more. The
slice *count* is `block_slice_grid` (default `[1, 7]` in `table.yaml`); override it
per entry too (e.g. `!define block_slice_grid: [1, 5]`). Both default in `table.yaml`
as `!set_default`, so any entry `!define` wins.

**Colour-scale quantiles** (auto vmin/vmax = these percentiles of the data; narrower
spread = more contrast / outlier clipping):
- `!define block_slice_vlim_quantiles: [lo, hi]` — the 7 z-slices (each auto-scales
  to *its own* values). Default `[0.02, 0.98]`.
- `!define vlim_quantiles: [lo, hi]` — the 2D value heatmaps + the 3D cube faces.
  Default `[0.02, 0.98]`.

Wiring:
- `table_entries/<stem>.yaml` — **the per-plot config** (above); includes `table.yaml`.
- `table.yaml` — thin shared base: pins the constant table knobs (`block_slice_grid
  [1, 7]`, `block_slice_zrange`, `block_slice_all_ticks true`, `best_replicate_only
  true`, `held_out true`) on top of `dataset_table.yaml`.
- `table_selectors/<stem>.yaml` — one `DBSource` content list per panel (the same
  experiment/recipe/calibration selector as the matching `<stem>.yaml` entry).
- `table_run.yaml` — broodmon launcher: one `jeanplot +table_entries/<stem>.yaml`
  job per panel (just adds output dir / stem / dpi).

**Dimensionality note.** Only `dualRegion` is 2-input (a 2D cell). The other six
recipes are **3-input** → 3D 7-slice strips. `tripleRegion2D` and `bandpass` are
3-input recipes the original fig4 panels showed as 2D *projections* (a 2-element
`input_order`); the table's prediction pipeline needs a full-rank order, so the
table replot renders them at native dim = 3D. `cascades` (recipe `CascadeCsy4Pgu`)
is likewise 3-input → rendered as a 3D cube + 7-slice strip; the standalone panel's
hand-tuned 1D dose-response overlays (`cascades_1D` / `cascades_1D_multi`) stay
separate — they don't map to the table's auto-panel dispatch (same reason the SI
tables skip custom 1D).

**Cascade cross-reporter replicate (marker-blind gRMSE, fixed 2026-07-02).** The cascade
biological-replicate group pools the original iRFP720 recipe
(`2023-10-10_Cascades_CCv4_2_CascadeCsy4Pgu`) with a 2025 `REPEATSv2bgrm` **mMaroon1**
reporter-twin repeat — the same circuit measured with its cotx-3 tracer swapped iRFP720→mMaroon1
(the marker-blind fingerprint groups them; only cotx-3's tracer differs, all logic + the mNeonGreen
output are identical). Two paths, deliberately split:
- **Prediction path** (`build_support_prediction`, `select_replicate`, `aggregate_runs`) stays
  RAW-protein-name: the model network asserts on its real columns, so a run is predicted on the
  anchor network only when its reporters match. `best` therefore ranks only the anchor-matching
  runs (shows the iRFP720 run), and the pooled Prediction cell / `aggregate_runs` support skip the
  twin. BUT an **explicit** `experimental_replicate=<N>` that selects the mMaroon1 twin now predicts
  it on **its OWN network** (`select_replicate`: `pred_net = network_pd if reporters match else the
  run`) — it is the same structural circuit, just relabeled — so `--experimental-replicate=2` shows
  the mMaroon1 cube + a real prediction (before this it returned a `None` run and crashed the
  caption). The network *diagram* cell still shows the iRFP720 anchor (structurally identical).
- **Surface-comparison path** (`rep_grmse_for`, `model_grmse_for`, the gRMSE matrix via
  `_matrix_surface`) is MARKER-BLIND: surfaces align on `surface_align_key` = per-axis role tokens
  from `structkey.input_axis_roles` (each tracer → the marker-blind structural key of its cotx),
  so `output(dose)` surfaces of the same circuit compare axis-for-axis regardless of tracer. This
  is why the rep-gRMSE pill (**0.052**) and the matrix's bottom row are now populated instead of
  grey/`None`. Before the fix the two runs read as different reporter sets → the whole repeat-#2 row
  was NaN (grey). Same-fluorophore comparisons are byte-identical (role keys are a bijection with
  names ⇒ consistent joint permutation ⇒ `grid_rmse` invariant; verified across 6 groups).

**1D y-slice companion — `cascades_1D_pred_vs_data.yaml`.** The 1D decomposition of a cube z-slice:
prediction and measured as **two SEPARATE side-by-side plots**. **Cube-aligned axes** (`marker_axes`:
eBFP2=x=input0, mKO2=y=input1, 3rd tracer iRFP720/mMaroon1=z=input2), so at a fixed z each plot shows
output vs eBFP2, one line per **mKO2 (y) slice**. Pins **`SMN`** (recovers the cascade; `SMLblLbrN`
flatlines it — see the caveat above). All knobs are `--flag` / `++`:
- `replicate` — 1-based biological repeat (1 = iRFP720 2023 run, 2 = mMaroon1 2025 `REPEATSv2bgrm`);
  sets the circuit for BOTH plots.
- `z_pred_raw` / `z_data_raw` — the fixed z (3rd tracer) in **raw fluorescence**, INDEPENDENT for the
  prediction vs the measured plot (default `300000` each). Raw→latent via `latent_value` on `_rescaler`.
- `slice_values` — the mKO2 (y) slice values, latent (default `[0.14,0.25,0.375,0.45]` ≈ 1e4…3e5).
- `plot_width` / `plot_height` — per-plot size, default `2` / `3` (**w:h = 2:3**).
- `cmap_name` / `cmap_min` / `cmap_max` — line colormap (default `bc_blues`) and its colour-scale
  min/max (fractions of the colormap, light→dark; `slice_colors` helper).
- `vlims` / `vlims_pred` / `vlims_data` — output-axis limits. `vlims` is the shared default; set
  `vlims_pred` / `vlims_data` to give the two plots **independent** v-ranges (null → inherit `vlims`).
- `legend_kwargs` — spread into `ax.legend()`; default = a white box at 0.8 opacity
  (`{frameon: true, facecolor: white, framealpha: 0.8}`).

Scalar knobs take `--flag`; **list knobs** (`slice_values`, `vlims*`, `xlims`) must use the `++`
context form (dracon's `--flag` doesn't parse a `[...]` string):

```bash
jeanplot +figures/fig4/cascades_1D_pred_vs_data.yaml                                    # rep 1, z=2e5 both
jeanplot +figures/fig4/cascades_1D_pred_vs_data.yaml --replicate=2                      # mMaroon1 repeat
jeanplot +figures/fig4/cascades_1D_pred_vs_data.yaml --z-pred-raw=1e5 --z-data-raw=3e5  # independent z
jeanplot +figures/fig4/cascades_1D_pred_vs_data.yaml ++vlims_pred='[0.05,0.7]' ++vlims_data='[0.01,0.4]'
jeanplot +figures/fig4/cascades_1D_pred_vs_data.yaml --cmap-name=bc_reds --cmap-min=0.35 --cmap-max=0.95
jeanplot +figures/fig4/cascades_1D_pred_vs_data.yaml --plot-width=3 --plot-height=3     # aspect
```

## Run

```bash
# One panel
jeanplot +figures/fig4/dualRegion.yaml

# All panels in parallel via broodmon
broodmon +figures/fig4/run.yaml
```

The output PDF is named `<experiment>_<recipe>_<input-axes>.pdf` and
written under `$BIOCOMP_ROOT/Plots/<mode>/<model_signature>/pdf/<dataset_name>/`
(`<mode>` = `compact` by default; override the base dir with `-o <path>`).

## How this is wired

Each entry composes on `plot/jobs/dataset.yaml` via the local `_panel.yaml`
skeleton, which `!set_default mode: compact` (overridable). The entry
!defines the (experiment, recipe) selector as an inline `!DBSource` and the
per-panel `vlims/xlims/ylims/...`; the `compact` bundle
(`[diagram, circuit, ground_truth, prediction, mvp_row]`, SSOT in
`common/plot_modes.yaml`) and everything else (figure layout, panel styles,
dim-aware 2D/3D dispatch) flow from the shared primitive.

The row itself is composed declaratively from `!Paper*` objects in
`plot/fragments/per_network_row.yaml` (no `*_overrides` dicts, no composer). Axis
lims (`xlims/ylims/zlims/vlims`) are owned by the theme cascade
(`common/theme.yaml`); GT/prediction surfaces are tuned independently by a
`theme_overrides` rule keyed on the surface `id`:

```yaml
!define theme_overrides:
  SmoothPanel2D[id=prediction]:     { vlim_quantiles: [0.05, 0.95] }   # 2D surface
  "[id=prediction] CubeStackPanel": { vlims: [0.2, 0.9] }              # 3D cube
```

The circuit renders in the paper style (`PaperCircuit`, with `X₁/X₂` input tags).

## Caveats

- **`cascades_1D.yaml` and `cascades_1D_multi.yaml` are unchanged** —
  they use custom 1D-slice overlays with hand-tuned labels that don't
  map cleanly to `dataset_prediction`'s auto-panel dispatch. Convert
  them later if a 1D mode is added upstream.
- **Mode defaults to `compact`** but is a real knob: `++mode=full` for the
  busy row (adds blurb + noise-floor), `++mode=data` for schematic + circuit +
  ground-truth, or the `++panels='[...]'` escape hatch for an arbitrary panel set.
