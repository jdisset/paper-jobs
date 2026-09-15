# Promoter panel selectors (2026-07-12)

`!NetworkSet` selectors for the 2026-07-12 `PromotersCellTypes-{H,A,C}` experiments — the
first data with promoters other than hEF1a. The same 9 recipes were run in three cell lines
(H = HEK293FT, A = ARPE-19, C = CHO), so promoter x cell line is a clean cross. Calibration
`final-YF5EKX7OBZ47Q` in all three.

| File | Networks | Content |
|------|------|---------|
| `hek.yaml` | 15 | `2026-07-12_PromotersCellTypes-H`, cell_type defaults HEK293FT |
| `arpe19.yaml` | 15 | `2026-07-12_PromotersCellTypes-A`, stamped `cell_type: ARPE19` |
| `cho.yaml` | 15 | `2026-07-12_PromotersCellTypes-C`, stamped `cell_type: CHO` |
| `all.yaml` | 45 | `union(hek, arpe19, cho)` — the whole study in one pass |
| `heldin.yaml` | 39 | `all` minus the two 3-input composites — the `heldout` training arm |
| `heldout.yaml` | 6 | just `3Rv1_1_Prom` + `BPv3_3_Prom`, all 3 lines — what that arm predicts |
| `eval_heldout/` | 6 | thin include of `heldout.yaml` in a DIRECTORY — `biocomp-eval --eval-datasets` globs `*.yaml` in a dir, so a bare file argument silently evaluates **0 networks** and still exits 0 |
| `common_multiprom.yaml` | 15 | the 5 topologies shared with the hEF1a library, all 3 lines |
| `common_hef1a.yaml` | 22 | the **same 5 topologies, hEF1a-driven**, all 3 lines + older batches |
| `reporter_pairs.yaml` | (3) | not a selector: the SSOT promoter -> (recipe stem, reporter) map for the 3 recipes where a promoter drives a fluorophore. Read by `figures/fig1/promoter_sweep.yaml` |

Counts are networks as resolved against the live DB, i.e. **including** the 4 `All_Promoters`
networks per line. Earlier revisions of this table said 11 / 33, which are the counts after
dropping `All_Promoters` (what the topology tables plot); see below.

`_arm.yaml` is the parametrized base behind `heldin` / `heldout` / `common_multiprom`: bind
`rcp` (a recipe-name regex) and `set_name`, include it, and get that slice of the panel across
all three lines. It is the SSOT for the three per-line selector blocks those files used to
repeat.

`reporter_pairs.yaml` records the other half of the panel: the 1:1
`{hEF1a -> eBFP2, <promoter> -> <reporter>}` co-transfections. Every one shares the same
hEF1a-driven eBFP2 marker, so marker-vs-reporter density is that promoter's transfer curve
against a fixed hEF1a reference, which is what `figures/fig1/promoter_sweep.yaml` plots (the
uORF / transfection-ratio twin: promoter strength as the third weight knob). It also pins the
`hPGK_mNG` gotcha in machine-readable form, since that entry is hEF1a, not hPGK.

`common_topologies.yaml` is the SSOT list of those 5 topologies (name, per-arm recipe stem,
input count) plus, per arm, its selector and how its replicate figure is laid out (one cell
line per column for hEF1a's paired batches, one row of lines for the single-batch promoter
panel). `special_study/promoters/` reads it for both the cell-line recaps and the per-circuit
replicate figures.

The last two selectors are the paired arms — same circuits, promoters swapped — so their
cell-line recaps are directly comparable. `common_hef1a.yaml` carries a
second batch per line where one exists (HEK `2024-04-16` / `2023-11-17`, ARPE-19
`2026-06-04_ARPE19v2`) so the recap's diagonal (the within-line floor) is populated.

9 recipes resolve to 11 networks per line: the 3 promoter-characterisation recipes
(`CAG_mMaroon1`, `hPGK_mNG`, `UbC_mKO2`) each yield 2 one-input networks (each marker as
output of the other), plus 3 single-ERN circuits (`hPGK_CasE_1_1`, `UbC_Csy4_1_1`,
`CAG_Pgu_1_1`) and 2 three-input circuits (`3Rv1_1_Prom`, `BPv3_3_Prom`). One reporter pair
per new promoter, one single-ERN circuit per new promoter: the panel is symmetric by design,
which is what makes the hPGK asymmetry below a red flag.

## New promoters

Three promoters entered the parts-db with this experiment (`$BIOCOMP_PARTS_DB`):
`CAG`, `hPGK`, `UbC` — as `!Part {category: promoter}` in `primitives/parts.yaml`, as
`L0/L0.P.2_{CAG,hPGK,UbC}.yaml`, and in 8 new `L1/` plasmids
(`L1.ST1-2_{CAG_mMaroon1,CAG_Pgu,hPGK_CasE,UbC_mKO2,UbC_Csy4,UbC_CasER_Csy4,UbC_PguR_Csy4}`
plus `L1.ST1-2_mNeonGreen`).

## The mNeonGreen promoter mislabel (FIXED 2026-08-24)

**Resolved.** The wet lab confirmed the sample name: the plasmid behind `hPGK_mNG` is
mNeonGreen driven by **hPGK**, and it is a different plasmid from the hEF1a-driven
`L1.ST1-2_mNeonGreen`. The parts-db now carries both (see *The fix, as applied* below), so
model-based work no longer has to route around this. The history is kept because it explains
every hPGK number published before that date.

**This section previously claimed the opposite. It was wrong, and the error propagated into
`train/promoters/`, the two trained models, and the first cut of
`figures/fig1/promoter_sweep.yaml`.**

`hPGK_mNG` used to point at `L1.ST1-2_mNeonGreen`, whose parts-db record reads
`promoter: L0.P.2_hEF1a`. The old claim took that at face value and concluded the sample name
was a mislabel, that hPGK drives only CasE, and that `All_Promoters` is 3 promoters not 4.
Four independent lines of evidence say the **record** is the mislabel:

1. **Batch.** Eight L1 plasmids were created for this experiment on 2026-07-27. Seven carry
   their name's promoter (`CAG_mMaroon1` -> CAG, `UbC_Csy4` -> UbC, `hPGK_CasE` -> hPGK, ...).
   `L1.ST1-2_mNeonGreen` is the only one of the eight left at hEF1a, and the only one whose
   sample name claims a promoter its record does not have.
2. **Scope.** That plasmid is referenced by exactly the six recipes of this panel
   (`hPGK_mNG` and `All_Promoters` in each of the three lines) and nothing else in 51
   experiments. It was created for this panel. The pre-existing, genuinely hEF1a mNeonGreen
   plasmid (`L1.ST2-3_mNeonGreen`, 2026-05-22) is what the experiment uses for its
   single-colour and `ALL` controls, so the two are deliberately distinct.
3. **Design.** A sample named `All_Promoters`, in an experiment about four promoters, holds
   four reporters. Under the record it is hEF1a twice with hPGK absent; under the sample name
   it is one reporter per promoter.
4. **Edge counts.** The full arm sees `tc_rate` edges `{hEF1a 2824, CAG 30, UbC 33, hPGK 12}`.
   The panel gives the three new promoters symmetric treatment, so 12 against 30 and 33 is the
   anomaly. Moving the mNeonGreen TU to hPGK adds exactly the reporter-pair contribution the
   other two have (6 from `hPGK_mNG`, 12 from `All_Promoters`), landing hPGK on 30.

The measurements agree, though only qualitatively: in `All_Promoters` the mNeonGreen level
sits ~6x under eBFP2 in the same cells, where a genuine hEF1a x hEF1a pair of those channels
(`2024-12-11_uORFs/uORF_0x`) sits at ~0.94, and the same gap shows in the raw FCS against this
experiment's own `ALL` control. Do not read absolute strengths off those ratios: the same
arithmetic returns CAG 0.95 in HEK and 4.11 in ARPE-19, so it separates "hEF1a-strength" from
"much weaker than hEF1a" and nothing finer.

`reporter_pairs.yaml` and `figures/fig1/promoter_sweep.yaml` follow the sample name (hPGK),
and since 2026-08-24 so does everything model-based.

### The fix, as applied (2026-08-24)

It was **not** a one-line edit to `L1.ST1-2_mNeonGreen.yaml`: there are two physical
plasmids, and the hEF1a one is still used by other recipes. So a new part was added and the
recipes that meant hPGK were pointed at it:

| | promoter | used by |
|---|---|---|
| `L1.ST1-2_mNeonGreen` | `L0.P.2_hEF1a` (unchanged) | nothing in this panel any more |
| `L1.ST1-2_hPGK_mNeonGreen` | `L0.P.2_hPGK` (**new**) | `hPGK_mNG` + `All_Promoters`, all 3 lines |

The `hPGK_mNG` recipes had already been re-pointed at `L1.ST1-2_hPGK_mNeonGreen` before the
part existed, so any `biocomp-updatedb` in between died with `Unknown part:`. The three
`All_Promoters` recipes were still on the hEF1a part and were re-pointed too, which is what
makes that control one reporter per promoter.

Consequences, all now realised: recipe hashes changed (`biocomp-updatedb` re-run), and
`tc_rate` edges over **this panel** (`all.yaml`, 45 networks) now measure
**`{hEF1a 87, CAG 30, hPGK 30, UbC 33}`** — hPGK level with CAG and UbC, exactly the symmetry
the evidence above predicted, with the 18 edges moved off hEF1a. (The `{hEF1a 2824, ...}`
figures in point 4 are the whole *training set*, where hEF1a is nearly all of it; the panel
alone is the comparable scope.) Both promoter models were retrained from scratch
(`train/promoters/`); every hPGK number published before 2026-08-24 came from the mislabel
and should be read from the retrained models instead.

## Promoter-aware models

Until 2026-08-18 nothing could predict these circuits, and this section used to blame
`PART_EMBEDDINGS["tc_rate"].available_parts`. That was wrong, and worth correcting because
it made the fix look far more expensive than it is.

`transform_nn` takes `quantization_names` from the **compute config**, not from
`PART_EMBEDDINGS` - exactly as it takes 9 uORFs from `training_configs/base.yaml` while
`PART_EMBEDDINGS` lists 13. `PART_EMBEDDINGS` only supplies the promoter -> `tc_rate`
category mapping and the default part, and both already work: a promoter recipe's edges
come out carrying `tc_rate: ('hPGK',)` with no code change at all. What failed was only the
code book size, in `get_quantization_mask`:

```
ComputeStack.init, quantization_names ["hEF1a"]         -> ValueError: 'hPGK' is not in list
ComputeStack.init, ["hEF1a","CAG","hPGK","UbC"]         -> OK, tc qvalues (4, rate_dim)
```

So a promoter-aware model needs a **retrain**, but no code change and no compat path: every
existing pickle stores its own `quantization_names: ["hEF1a"]` and is untouched.
`training_configs/base.yaml` now exposes `!set_default promoter_names: [hEF1a]` (the default
keeps every existing job byte-identical) and `train/promoters/` sets all four. Once that has
run, these selectors plot in full `--mode` like any other dataset.

Those models now exist: `paper-jobs/models/promoters/{full,heldout}.bestmodel.pickle`
(`train/promoters/`, 2026-08-19), so these selectors plot in full `--mode` today.

For a model-free view, or with any pre-2026-08 model, plot them in **`--mode data`** (diagram + circuit + experimental),
which builds no ComputeStack and so never touches the code book:

```bash
jeanplot +paper-jobs/plot/jobs/dataset_table.yaml -d paper-jobs/data/promoters/hek.yaml \
         --mode data --show-promoter-labels true --show-marker-tus true \
         -o "$BIOCOMP_ROOT/Plots/tables/promoters" ++flat_output=true
```

Both schematic flags are `PaperCircuit` knobs (`paper-jobs/common/panels.yaml`) and both are
**off by default**, because for every recipe before this panel they would only add noise:

- `--show-promoter-labels` names each promoter above its arrow. Pre-2026-07 recipes are
  hEF1a-only, so the label says nothing. The label always exists (jeanplot's `Promoter` is an
  `AutoLabelMixin`, like `ERN` / `FluoMarker` / `UorfGroup`); the toggle only flips its `show`
  in the genetic-schematic jstyle cascade, whose hidden default lives in
  `biocomptools/configs/themes/genetic_schematic.yaml`.
- `--show-marker-tus` draws the co-transfection **marker** TUs in full instead of collapsing
  them to the `<-> eBFP2 (xN)` chip on the cotx group (maps to `CircuitPanel.hide_marker_tus`).
  A marker cassette is normally the same constitutive promoter -> fluorophore in every circuit,
  hence the default; here the marker's promoter is part of the experiment, so it must be shown.

Together they make the comparison legible: `3Rv1_1_Prom` reads
`hEF1a->eBFP2 / hPGK->CasE / UbC->Csy4` on X1, `hEF1a->mKO2 / CAG->PgU / UbC->Csy4` on X2,
`hEF1a->mMaroon1 / hEF1a->mNeonGreen` on X3.

`All_Promoters` is dropped from the **tables** by `filter_compatible` (4 co-transfected
reporters with no ERN). It is a promoter-strength control rather than a circuit (one reporter
per promoter: hEF1a -> eBFP2, CAG -> mMaroon1, hPGK -> mNeonGreen, UbC -> mKO2), so it has no
row to draw - but it resolves to 4 well-formed 1-input networks whose data matches
(`X.shape[1] == nb_inputs`), and `train/promoters/` trains on it: all four promoters in one
cell is the purest promoter-strength signal in the panel.

## Distance matrices

`plot/jobs/distance_matrix.yaml` needs no model either — it is data-vs-data gRMSE:

```bash
jeanplot +paper-jobs/plot/jobs/distance_matrix.yaml -d paper-jobs/data/promoters/all.yaml \
         -o "$BIOCOMP_ROOT/Plots/tables/promoters"
```

33 surfaces (11 networks x 3 lines). Only 96 of the 528 pairs are defined — gRMSE needs a
shared input-protein set — so the matrix is block-diagonal over 6 blocks: 1D x=eBFP2 (9),
1D x=mMaroon1/mNeonGreen/mKO2 (3 each), 2D eBFP2/mMaroon1 (9), 3D eBFP2/mKO2/mMaroon1 (6).

As of 2026-07-27, over those 96 pairs:

| comparison | n | median gRMSE | range |
|---|---|---|---|
| same circuit, different cell line | 33 | 0.042 | 0.019 – 0.167 |
| different circuit | 63 | 0.081 | 0.018 – 0.322 |

Cell-line recap (same-circuit gRMSE, RMS-pooled over circuits): ARPE-19–CHO 0.071,
ARPE-19–HEK 0.059, CHO–HEK 0.056. Its **diagonal is grey**, not zero: the diagonal is the
within-line floor (one circuit, one line, two batches) and this panel has a single batch per
line. For a populated diagonal, and for the promoter-vs-hEF1a contrast on matched
topologies, use `special_study/promoters/crossline_recap.yaml`.

Read it carefully: circuit identity moves the surface ~2x more than cell line **at the
median**, but the two distributions overlap heavily (the largest same-circuit cross-line
distance, 0.167, exceeds most cross-circuit ones). The clean separation is in the 1D
x=eBFP2 block, where cross-promoter distances reach 0.32 — that is the promoter-strength
signal the panel was built to measure. The recap values (0.056–0.071) sit just above the
HEK between-experiment reproducibility band (0.02–0.05, see `data/cell_types/`), so cell
line remains a real but second-order axis here — consistent with `figures/fig5/celltype/`.

## Caveats

- Validate against the live DB with
  `biocomp-check --dataset paper-jobs/data/promoters/all.yaml`.
- The active DB is `$BIOCOMP_ROOT/biocomp_newnet.sqlite`; `BIOCOMP_SQLITE_DB_PATH` must point
  at it (the shell default `biocompdb.sqlite` is an empty file).
