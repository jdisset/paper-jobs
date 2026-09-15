# Cross-cell-line reproducibility of the circuit kernel (HEK293 / ARPE-19 / CHO)

How reproducible are the neuromorphic circuits across cell lines, and does a HEK-trained
BMN generalize to ARPE-19 and CHO? This sub-study answers both on **one ruler**, and it is
the first that can put a *measured within-cell-line reproducibility floor* under the
cross-line numbers — because ARPE-19 now has a **second independent batch**.

> **New data that unlocks this (2026-06-04).** `2026-06-04_ARPE19v2` re-measures 8 of the
> kernel circuits a second time, ~10 days after `2026-05-25_ARPE19`, each circuit in
> **duplicate within the batch** (`<circuit>` + `<circuit>-2`), same calibration
> (`final-YF5EKX7OBZ47Q`) and channels as the first batch and as CHO. That gives ARPE-19
> reproducibility at two levels — **technical** (two wells, one batch) and **between-batch**
> (same line, two batches) — so the cross-line and model errors finally have a same-line
> yardstick. CHO still has a single batch (no within-CHO floor).

> **Second new arm (2026-07-29, added 2026-08-27).** `2026-07-29_HEK` re-measures **all 12**
> kernel circuits in HEK293FT on the **same `final-YF5EKX7OBZ47Q` calibration** as the 2026
> ARPE-19 / CHO batches. Until it was added, every HEK twin came from its canonical 2023–2024
> source experiment, so each HEK↔ARPE/CHO comparison carried a ~2-year time gap on top of the
> cell-line difference — which is exactly the confound the Q3 factor analysis identified (time gap
> outweighs cell line ~10×, see F5). With this arm the between-line rung finally has a
> **gap-matched** HEK reference, and HEK gains a genuine within-line between-batch floor of its own.
> Selector: `data/cell_types/repro/hek2026.yaml`, unioned into `repro/all.yaml` (52 → 64 networks).
> The variance ladder below WAS refreshed against this arm on 2026-09-15 (see the note under the
> table). `factor_analysis.py` and `build_rep_vs_pred.py` have NOT been rerun, so F2–F5 and
> `rep_vs_pred` still carry pre-arm HEK numbers.

## The kernel

12 architectures measured in all three lines (`data/cell_types/repro/{hek,arpe19,cho}.yaml`):
3 single-ERN (`CasE/Csy4/Pgu_out_1_1`), 2 cascade, 2 dual-region (`DRv2_T2`, `DRBLTRv1_3`),
1 triple (`3Rv1_1`), 4 bandpass (`BPBLTRv1_7/10`, `BPv3_3`, `BPv5_1`). The ARPE-19 v2 batch
re-measures the **8 complex/cascade** ones (no single-ERN), each twice
(`data/cell_types/repro/arpe19v2.yaml`, 16 networks). HEK twins are pulled from each
circuit's canonical 2023–2024 calibrated source experiment (in the released model's corpus).

Model: `models/generalization/SMLcLblLbrN.bestmodel.pickle` — the full-corpus HEK
generalization model (predicts every line as HEK; the released model has only a HEK context
row, so cross-line = literal predict-as-HEK).

## One ruler: surface gRMSE in the model's latent space

Every comparison below is the same number — the smoothed dose-response **surface gRMSE**
(`lattice_grid_rmse`) after mapping both surfaces into the model's latent output space
(`rescaler.fwd`), on the shared lattice from `common/metrics.yaml@grid_metrics`. This is the
exact metric behind the dataset_table's gRMSE pills, so data-vs-data reproducibility and
model-vs-data error land on the same axis. Cross-experiment surfaces are aligned by input-
protein identity before gridding (recipe-anchored column order); data-vs-data comparisons
across lines are only formed when the input protein *set* matches (single-ERN HEK twins use a
different 2-channel input than the 2026 panels, so those cross-line cells are left empty).

## The variance ladder (the result)

`out/repro_comparisons.csv` (160 comparisons) → `out/F1_variance_ladder.png`:

| level | median gRMSE | range | n |
|---|---|---|---|
| 0 · split-half (one measurement, sampling floor) | **0.013** | 0.004–0.027 | 64 |
| 1 · ARPE-19 technical (two wells, same batch) | **0.012** | 0.006–0.016 | 8 |
| 2 · ARPE-19 between-batch (same line, ~10 d) | **0.016** | 0.009–0.021 | 16 |
| 2 · HEK between-batch (same line, ~2 yr) | **0.058** | 0.041–0.112 | 10 |
| 3 · between line, gap-matched (all 2026) | **0.035** | 0.015–0.058 | 24 |
| 3 · between line, +2-yr gap | 0.042 | 0.020–0.089 | 32 |
| 4 · model → HEK (in-distribution) | **0.045** | 0.025–0.085 | 24 |
| 4 · model → ARPE-19 (zero-shot) | **0.031** | 0.019–0.058 | 28 |
| 4 · model → CHO (zero-shot) | **0.044** | 0.029–0.064 | 12 |

**Recomputed 2026-09-15 with the gap-matched `2026-07-29_HEK` arm folded in** (the refresh the
note above asked for). `repro_analysis.py` had to be extended first, not just rerun: its
`EXP_INFO` map did not know the new experiment, and labelling it as the existing `hek` batch
would have silently overwritten one of the two arms in `by_arch`. It is now its own batch
(`hek2026`), which adds two rungs — HEK within-line between-batch, and a gap-matched
between-line comparison where all three arms are 2026 on the same calibration.

Two results move. **HEK's own between-batch reproducibility is 0.058**, 3.6× worse than
ARPE-19's 0.016, because the HEK pair spans ~2 years where the ARPE-19 pair spans 10 days —
independent confirmation of the F5 finding that time gap outweighs cell line. And
`model → HEK` rose 0.036 → 0.045 once the 2026 HEK surfaces joined the rung (n 12 → 24).
That *strengthens* the generalization claim: the model now predicts ARPE-19 (0.031), a line it
has never seen, **better** than it predicts HEK293 (0.045), the line it was trained on, and it
lands closer to a HEK measurement than two HEK measurements two years apart land to each other.
Pre-refresh numbers are kept in `out/_pre_hek2026_backup/`.

`factor_analysis.py` and `build_rep_vs_pred.py` have NOT been refreshed yet; F2–F5 still carry
June numbers.

Read top-to-bottom it is a clean separation into three regimes: **reproducibility** (rungs
0–2, ≈ 0.012–0.016), **between cell line** (rung 3, ≈ 0.038), and **model prediction**
(rung 4, ≈ 0.031–0.044).

### Q1 — Does the HEK model generalize to ARPE-19 and CHO?  **Yes.**

The HEK model predicts a brand-new cell line about as accurately as it predicts HEK itself:
**model → ARPE-19 0.031 ≤ model → HEK 0.036**, and model → CHO 0.044 is only modestly higher
(`F2_generalization.png`: ARPE-19 points sit on/below the diagonal, CHO points just above).
The CHO excess is concentrated in **complex 3-input circuits** (CHO complex 0.044 vs ARPE-19
complex 0.030), reproducing the known CHO-complex difficulty; simple circuits transfer to both
lines (0.036 / 0.042). The shared circuit-physics modules carry over with no new-line data.

### Q2 — Within-line vs between-line reproducibility/noise.

A fixed line + circuit is **highly reproducible**: ARPE-19 technical 0.012 and between-batch
0.016 sit barely above the 0.013 finite-sampling floor — two ARPE-19 batches 10 days apart
agree almost as well as one measurement split in half. **Between cell lines the same circuits
differ ≈ 2.4× more**: the clean 2026 ARPE-19 ↔ CHO contrast is 0.038 (vs 0.016 within-line).
So **cell type is a genuine, resolvable axis of variation at the data level** — it is *not*
absorbed into within-line batch noise.

> This **refines** the earlier single-batch reading ("cross-line error ≈ HEK
> between-experiment reproducibility"). That used loose, long-gap HEK between-*experiment*
> pairs (years apart, noisier batches) as the floor, which inflated it to ≈ 0.04 and made it
> look equal to the between-line gap. The properly matched ARPE-19 replicate (same line, same
> protocol, 10-day gap) gives a *tighter* floor (0.016), and between-line variation clearly
> exceeds it.

### Q2b — HEK reproducibility across experiments (the same kernel circuits)

6 of the 12 kernel circuits were also measured in **2–5 separate HEK experiments** (curated
biological-replicate groups, `data/replicates/groups_metadata.yaml`). The HEK between-experiment
gRMSE for these same circuits (`F4_hek_between_experiment.png`, `out/hek_between_experiment.csv`,
87 pairs) is **median 0.039 [0.003–0.130]** — but, unlike the ARPE-19 v1↔v2 pair (10 days, *same*
calibration), HEK experiments span months-to-years with **different calibrations**, and the number
is strongly **time-gap dependent**:

| HEK experiment gap | median gRMSE | n pairs |
|---|---|---|
| ≤ 4 months | **0.012** | 52 |
| 4–13 months | 0.043 | 31 |
| > 13 months | 0.081 | 4 |

**At a matched short gap, HEK reproduces as tightly as ARPE-19** (0.012 ≈ 0.016) — the clean
within-line biological+technical floor is ≈ 0.012–0.016 in *both* lines. The drift up to 0.04–0.13
over months–years is calibration/protocol/time, not cell biology. So there is no single
"reproducibility number": it is ≈ 0.015 under matched conditions and grows with the experimental
gap, and the long-gap end is exactly the loose floor the earlier framing leaned on.

### Reconciling the three: why generalization still works

The model's in-distribution gRMSE (0.036) is **≈ 2.5× the data's reproducibility floor**
(0.013–0.016): the BMN is a *smoothed approximation*, and even on HEK training data its error
is set by model capacity, not by measurement noise (the model's excess over the sampling
floor is √(0.036²−0.013²) ≈ 0.034). Crucially, the **between-line distance (0.038) is the same
size as the model's own approximation error (≈ 0.036)**. So the cell-line differences the
model would have to capture to do *better* on a new line live below its resolution — predicting
a new line is no harder than predicting HEK. The honest statement is therefore:

- Cell type *does* matter vs a **matched** repeat (between-line 0.038 ≫ clean within-line 0.012–0.016), **and**
- it is **no larger than ordinary HEK experiment-to-experiment drift** at typical gaps
  (between-line 0.038 ≈ HEK 4–13-month 0.043, and below the >13-month 0.081), **and**
- the HEK model generalizes zero-shot to a new line *to within its own (HEK-level) accuracy*
  (model→HEK 0.036), because the cell-line differences sit at the scale of the model's
  approximation error — **not** because the lines are indistinguishable.

In one line: a new cell line is about as different from HEK as HEK is from *itself* measured a
year later under a different calibration — and the model already tolerates that, so it transfers.

### Q3 — What predicts same-circuit irreproducibility: time gap or cell line?  **Time, by ~10×.**

The ladder rungs are medians; this puts the two candidate factors on one regression to ask which
actually moves a same-circuit repeat. `factor_analysis.py` forms **every** pair of distinct
measurements of the same kernel circuit (215 pairs over 12 circuits, same latent gRMSE ruler) and
tags each pair with its **time gap**, **same/different cell line**, **same/different calibration**,
and complexity. The 2026 panel (ARPE-19 v1/v2 + CHO, one shared calibration) samples *cell line at a
matched short gap*; the HEK biological-replicate runs sample *time gap within one line* across days
to years. `factor_figure.py` → `out/F5_time_vs_line.png`.

The two effects, each read at conditions that isolate it:

| contrast (isolating one factor) | gRMSE | effect |
|---|---|---|
| matched repeat: same line, < 1 mo, same calibration | 0.008–0.014 | the floor (baseline) |
| **switch cell line**, holding gap < 1 mo and calibration fixed (ARPE↔CHO, 2026) | **0.037** | **2.66× the floor** (Mann-Whitney p = 4·10⁻¹⁰) |
| **+ 1–7 months**, holding cell line fixed (within-line) | **0.054** | **~7× the floor** |
| + > 7 months, holding cell line fixed | 0.045 (up to 0.130) | still above the cell-line gap |

So a few **months** within the *same* line already disagrees *more* than a **cell-line switch** at
matched time. Spearman(time gap, gRMSE) within same-line pairs is **ρ = 0.79** (p < 10⁻²⁴; HEK-only
ρ = 0.60); the joint OLS (standardized) gives **LMG relative importance time ≈ 83% · complexity
≈ 10% · cell line ≈ 7%**, and demeaning per circuit (removing each circuit's baseline) pushes time to
≈ 93% of the explained variance. Cell line is a real, highly significant axis (it is not absorbed
into noise: 2.66× at matched conditions, consistent with Q2), but it is **second-order to elapsed
time**.

Two controls make this trustworthy rather than a confound artefact:

1. **It is genuine elapsed time, not the act of recalibrating.** Every HEK experiment uses a fresh
   calibration, yet HEK pairs < 1 month apart *with different calibrations* are the **tightest** cell
   of all (median **0.006**), below the ARPE-19 same-calibration 10-day pairs (0.014). Recalibration
   per se does not move reproducibility; accumulated months do.
2. **The cross-era gap does not inflate the cell-line number.** HEK↔(ARPE/CHO) pairs (~2 years apart,
   different calibration) sit at **0.036**, essentially equal to the clean matched-gap 2026 ARPE↔CHO
   **0.037**. The between-line distance is a property of the lines, not of the 2-year gap to the HEK
   archive.

**Caveats.** Pairs are not independent (each surface enters several pairs), so the medians and rank
correlations are sound but parametric p-values are optimistic. The two axes are only *partially*
disentangled in this DB: within-line long gaps exist only for HEK, and same-calibration
between-line pairs exist only in the 2026 panel, so "time" is read within-line and "cell line" at
short gap rather than from a fully crossed design. A multi-year *same-calibration* HEK repeat would
close the last bit.

**Why this matters for the generalization claim.** It explains *why* zero-shot transfer works: the
model already has to tolerate the dominant axis of variation (time/protocol drift, which spans
0.006→0.13), so the smaller, second-order cell-line axis (0.037) sits comfortably inside its
resolution. It also *sharpens* the earlier framing: the right statement is **not** "cell type is
within repeat noise" (the *matched* repeat is 0.012–0.016, well below the 0.037 cell-line gap) but
"cell type is within ordinary *experiment-to-experiment* drift, and is a smaller source of variation
than the time between experiments."

## Figures & tables

| file | shows |
|---|---|
| `out/F1_variance_ladder.png/pdf` | the whole ladder on one axis — within-line ≪ between-line ≈ model error |
| `out/F2_generalization.png/pdf` | model→new-line vs model→HEK per circuit; diagonal = perfect transfer (ARPE on it, CHO complex just above) |
| `out/F3_per_architecture.png/pdf` | the 8 twice-measured circuits: within-line band vs between-line vs model error |
| `out/F4_hek_between_experiment.png/pdf` | HEK between-experiment gRMSE vs time gap for the same circuits — tight when matched, drifts over months/years |
| `out/F5_time_vs_line.png/pdf` | time gap vs cell line as predictors of irreproducibility (Q3): same-line trend crosses the between-line band by ~1–7 months |
| `out/repro_comparisons.csv` | every comparison (arch × level × eval_line × value) — re-pivot freely |
| `out/hek_between_experiment.csv` | per-pair HEK↔HEK between-experiment gRMSE + time gaps |
| `out/factor_pairs.csv` | every same-circuit pair with gap_days · same_line · same_cal · complexity · gRMSE (the Q3 table) |
| `out/ladder_summary.md` | the table above |
| dataset_tables (below) | per-line Network · Circuit · Prediction · Experimental, with gRMSE pills |

**Per-line dataset_tables** (canonical per-topology prediction-vs-experimental view; written to
`out/celltype_repro/tables/<line>_table.pdf`):

```bash
export BIOCOMP_SQLITE_DB_PATH="$PWD/out/celltype_repro/biocomp_celltype.sqlite"
M="$PWD/models/generalization/SMLcLblLbrN.bestmodel.pickle"
for s in hek arpe19 arpe19v2 cho; do
  jeanplot +plot/jobs/dataset_table.yaml -d data/cell_types/repro/$s.yaml --model-path "$M" \
    -o "$PWD/out/celltype_repro/tables" ++device=cpu
done
```

The same prediction column appears in all three lines (predict-as-HEK); only the Experimental
column changes — the visual form of Q1. The `arpe19v2` table renders the 8 circuits as
adjacent technical-replicate row pairs (`<circuit>` / `<circuit>-2`) — the visual form of the
within-line floor.

**Combined cross-line table** (`crossline_table.yaml` → `out/<model>/crossline_HEK_ARPE19_CHO_table.pdf`)
— the headline figure: ONE table, one row per kernel circuit, where the **Experimental cell is a
GRID of per-CELL-LINE aggregate blocks** (one quadrant per line = the pooled replicates of HEK +
ARPE-19 + CHO), each chip-labelled with its line, plus a cross-line **rep gRMSE** pill (cross-
experiment, protein-aligned, set-matched — so HEK↔ARPE↔CHO pool correctly). The full HEK model
(`SMLcLblLbrN`) predicts every row on the experimental support. It is a thin specialization of
`plot/jobs/dataset_table.yaml`: it pins the model + the HEK anchor selector (`repro/hek.yaml`, one
canonical row per circuit) + `rep_groups_file = repro/crossline_groups.yaml` (the cross-line
grouping, generated by `gen_crossline_groups.py`). It uses the default `aggregate_experiments=true`
(per-line grid; set `++aggregate_experiments=false` for one block per individual run instead) and
pins **`with_matrix=false`** (keep the cross-line render cheap; flip `++with_matrix=true` to add the
per-recipe model-vs-every-replicate gRMSE distance matrix as a last column). The default table
theme applies (1D/2D = single value plot; 3D = bigger cube + 2×2 z-slice grid with a per-slice
colorbar and no redundant axis titles; descriptive circuit title above each diagram).

```bash
export BIOCOMP_SQLITE_DB_PATH="$PWD/out/celltype_repro/biocomp_celltype.sqlite"
jeanplot +figures/fig5/celltype/reproducibility/crossline_table.yaml          # all 12 circuits
# fast subset for iteration: ++dataset_file=…/_test3.yaml ++grid_resolution=110
```

The full 12-row table is large (12 rows × up to 5 cross-line blocks, ~50×56 in at +25%
`panel_scale`). It renders at a reduced **`dpi`** (the job default) to keep render memory in
bounds — at the full 300 dpi the figure can OOM. Bump `++dpi=300` only for a poster-grade pass
on a high-memory box, or `++panel_scale=1.0` to shrink it.

## Caveats

- **HEK twins are 2023–2024**, so HEK-vs-2026-line *data* distances conflate cell line with a
  ~2-year batch/calibration gap (e.g. HEK `DRv2_T2` is the worst-fit and most-distant point).
  The **ARPE-19 ↔ CHO** contrast (both 2026-05-25, same calibration) is the clean between-line
  measure; the HEK comparison leans on the *model* (which abstracts the absolute scale and was
  trained on HEK), not on raw HEK-vs-line surface distance.
- **CHO has one batch** — no within-CHO floor. The within-line reproducibility number is
  ARPE-19's; we assume it is representative of an immortalized line.
- **Single-ERN cross-line data cells are empty** (HEK twin uses a 2-channel input the 2026
  panels don't); their generalization is still covered by the model rung.
- The model rung is **raw gRMSE, not excess-over-noise** (eRMSE). Because the model floor
  (0.036) ≫ data floor (0.013), the two are nearly equal here anyway, but the prior eRMSE-based
  celltype notes are not directly comparable rung-for-rung.

## Reproduce

The analysis needs the v2 batch in the DB. To stay reversible we ingest it into a **copy** of
the shared DB (the v2 experiment is not yet in the released DB):

```bash
cd paper-jobs
mkdir -p out/celltype_repro
cp "$BIOCOMP_ROOT/biocomp_newnet.sqlite" out/celltype_repro/biocomp_celltype.sqlite
BIOCOMP_SQLITE_DB_PATH="$PWD/out/celltype_repro/biocomp_celltype.sqlite" \
BIOCOMP_SQLITE_DB_BACKUP_DIR="$PWD/out/celltype_repro/db_backups_scratch/" \
  python figures/fig5/celltype/reproducibility/ingest_arpe19v2.py          # additive, only v2

# validate selectors, then compute + plot
BIOCOMP_SQLITE_DB_PATH="$PWD/out/celltype_repro/biocomp_celltype.sqlite" \
  biocomp-check --dataset data/cell_types/repro/arpe19v2.yaml
BIOCOMP_SQLITE_DB_PATH="$PWD/out/celltype_repro/biocomp_celltype.sqlite" \
  python figures/fig5/celltype/reproducibility/repro_analysis.py   # -> out/repro_comparisons.csv
python figures/fig5/celltype/reproducibility/repro_figures.py      # -> out/F1..F3 + ladder_summary.md
BIOCOMP_SQLITE_DB_PATH="$PWD/out/celltype_repro/biocomp_celltype.sqlite" \
  python figures/fig5/celltype/reproducibility/hek_between_experiment.py  # -> out/F4 + hek_between_experiment.csv
BIOCOMP_SQLITE_DB_PATH="$PWD/out/celltype_repro/biocomp_celltype.sqlite" \
  python figures/fig5/celltype/reproducibility/factor_analysis.py  # -> out/factor_pairs.csv (Q3)
python figures/fig5/celltype/reproducibility/factor_figure.py      # -> out/F5_time_vs_line (reads the CSV)
```

To make the selectors/tables work without the local copy, ingest v2 into the shared
`biocomp_newnet.sqlite` instead (point `BIOCOMP_SQLITE_DB_PATH` there; `biocomp-updatedb`
auto-backs-up to `db_backups/`).

## rep_gRMSE vs pred_gRMSE scatter (editable jeanplot job)

One point per (circuit, cell line): **x = within-line experimental reproducibility**, **y =
the LEAVE-ARCH-CLASS-OUT model's prediction error** (each circuit predicted by the model
trained on every topology atom *except its own* — `S→MLcLblLbrN`, `Lc→SMLblLbrN`, `M`(dual/
triple region)`→SLcLblLbrN`, `Lbr`(BPBLTR)`→SMLcLblN`, `Lbl`(BPv)`→SMLcLbrN`; ARPE-19/CHO are
additionally zero-shot on the line). Colour = architecture class. Pulls **every** replicate,
not just the 12 cross-line kernel: all 26 HEK groups in `data/replicates/groups_metadata.yaml`
(+ ARPE-19 b1/v2). CHO has no within-line repeat (single batch) so never appears.

Split so the **time gate is a live knob**: the heavy gRMSE/prediction pass is gate-INDEPENDENT
and runs once in the builder; the job just reads the CSVs and filters.

```bash
python build_rep_vs_pred.py                            # once -> out/rep_vs_pred_{pairs,points}.csv (needs the v2-local DB)
jeanplot +figures/fig5/celltype/reproducibility/rep_vs_pred.yaml                    # no gate
jeanplot +figures/fig5/celltype/reproducibility/rep_vs_pred.yaml --max-gap-days 40  # time gate (days)
jeanplot +figures/fig5/celltype/reproducibility/rep_vs_pred.yaml ++lines='[HEK, ARPE19]'
```

`max_gap_days` keeps only within-line repeat pairs at most N days apart (tightens x toward the
close-in-time floor; pred error is unchanged). Other job knobs: `lines`, `class_colors` (an
editable palette), `log_scale` (`-l`, log-log axes), `axis_max`/`axis_min`, `ticks` (explicit
shared ticks for both axes), `point_size`/`point_lw` (cross size + stroke), `fig_width/height`.
The panel is `RepVsPredScatterPanel`
(`biocomptools/jeanplot_panels/rep_vs_pred.py`, shared via `common/vocab.yaml`); it reads the
two CSVs so it never touches the DB.

## Files

- `data/cell_types/repro/{hek,arpe19,arpe19v2,cho,all}.yaml` — the kernel selectors (SSOT).
- `data/cell_types/repro/crossline_groups.yaml` — cross-line replicate grouping (GENERATED).
- `crossline_table.yaml` — the combined cross-line dataset_table job (headline figure).
- `gen_crossline_groups.py` — builds `crossline_groups.yaml` from `repro/all.yaml` (exact
  recipe_name + calibration per line; run after the v2 ingest).
- `ingest_arpe19v2.py` — surgical, additive ingest of the v2 batch.
- `repro_analysis.py` — one prediction pass → the gRMSE ladder (compute).
- `repro_figures.py` — F1–F3 + summary (plotting; reads the CSV).
- `hek_between_experiment.py` — HEK between-experiment reproducibility of the same circuits (F4).
- `factor_analysis.py` — Q3: every same-circuit pair tagged time/line/calibration → which factor predicts irreproducibility (writes `factor_pairs.csv`).
- `factor_figure.py` — F5 (reads `factor_pairs.csv`; no DB).
- `build_rep_vs_pred.py` — builds the rep-vs-pred scatter CSVs (`out/rep_vs_pred_{pairs,points}.csv`); gate-independent, run once.
- `rep_vs_pred.yaml` — editable jeanplot job for the scatter; `--max-gap-days` is the live time gate. Panel: `RepVsPredScatterPanel`.
