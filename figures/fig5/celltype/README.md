# `figures/fig5/celltype/`: generalization to cell types (HEK → ARPE-19 / CHO)

Fig 5 shows the BMN's learned process modules generalizing across **circuit
architectures** within HEK. This sub-analysis asks the next question: do those shared
modules also generalize across **cell types**? A model trained on the full HEK corpus
plus a handful of circuits from a new line (ARPE-19 or CHO): can it predict that line's
*unseen* architectures better than blind HEK zero-shot?

The cell-type axis is one categorical `cell_type` context embedding (a 2-D variational
codebook row per line) concatenated onto every MLP input (`biocomp/context.py`). Adding a
line costs one codebook row; the shared modules are otherwise unchanged.

## The control that reframes everything: cross-cell-line error = HEK between-experiment reproducibility (2026-06-05)

The transfer story below kept hitting the same wall: zero-shot already works, few-shot
can't beat it. The obvious next question is *what is the error floor we're measuring
against* — is HEK→CHO eRMSE ~0.03 a **cell-line** effect, or just the ordinary variance
between two **experiments**? The cell-line panel (`2026-05-25_CHO`/`_ARPE19`) is a single
fresh experiment, so cell line is fully confounded with batch. To separate them, predict a
fresh HEK **experiment** the model never trained on and see how far off it is — same cell
line, only the batch differs.

The corpus pins specific experiments (`_resolve_corpus.py` dumps the 19 it trains on), so
several architectures sit in one in-corpus batch and a **twin batch that is held out**.
Eval the released non-KL base (`hek_base_ctx`, the study's best zero-shot model) on the
held-out twins — no retraining, same model that gives the CHO/ARPE numbers. Everything is
put on one per-circuit basis (signal channel = max eRMSE over a circuit's reporters, so the
two-readout HEK circuits compare to the single-readout cell-line circuits). Selectors
`data/cell_types/hek_batch_*`; driver `train/cell_types/hek_batch_control.sh`; analysis +
figure `batch_control_analysis.py` → `out/batch_control.png`.

| comparison (HEK293FT unless noted) | median eRMSE | what it is |
|---|---|---|
| in-distribution (NoiseFloor, batch IN corpus) | 0.008 | model fits its own training batch |
| HEK→HEK same line, **10-day-gap** experiment (uORF) | 0.021 | short-gap batch floor |
| HEK→HEK same line, **6-week-gap** 2026 bandpass (GRANT) | 0.050 | contemporaneous, nonlinear, noisier batch |
| HEK→HEK same line, **1.5-year-gap** experiment (NoiseFloor) | 0.040 | long-gap batch floor |
| **HEK→ARPE-19** zero-shot (new cell line, 2026) | **0.025** | simple 0.026 / complex 0.028 |
| **HEK→CHO** zero-shot (new cell line, 2026) | **0.033** | simple 0.007 / complex 0.047 |
| **HEK→iPSC** zero-shot (stem cells, `2026-04-19_iPS11`) | **0.024** | triple-region 3D 0.021 (at noise floor); cascades 0.028–0.048 |

**The new-cell-line error sits inside the HEK batch-to-batch band (0.02–0.05).** Predicting a
brand-new cell line costs no more than predicting the *same* cell line from a different
experiment. Cell type is not a distinguished axis of variation at this data scale; it is
absorbed into ordinary between-experiment variance. This makes the whole sub-study a
**positive robustness result** ("the shared modules transfer zero-shot across cell types, to
within experimental reproducibility"), not a failed "few-shot transfer" claim — and it
explains *why* few-shot can't help: there is no systematic cell-line signal above the batch
floor for ~6 circuits to capture.

**Stem cells extend the claim past immortalized lines.** The released model zero-shots the
full `2026-04-19_iPS11` iPSC panel (singles, cascades, dual/triple-region, bandpass) at median
0.024 — inside the band and *better than CHO* — with the 3-input triple-region predicted to its
noise floor (0.021). A more biologically distinct line does the *complex* circuits *better* than
CHO, which is strong evidence CHO-complex's 0.047 is a CHO-batch/data-quality effect, not a
cell-line-by-complexity interaction. Selector `data/cell_types/ipsc_all/`.

**The cleanest single number is a natural experiment (GRANT).** The released model trained
on *neither* GRANT batch, yet predicts the identical 2-input bandpass circuits of
`2026-02-17_GRANT` to the noise floor (eRMSE **0.001**) and the sibling `2026-03-28_grant2_m`
at **0.050** (per-circuit up to 0.12) — same model, same circuits, same cell line, 6 weeks
apart. A 50× between-experiment swing that brackets the entire cell-line gap. (Honest caveat:
`grant2_m` is also the noisier batch — higher kernel floor — so this is the upper end.) A
useful corollary: a model that encodes years of HEK data is a **cross-experiment consistency
check** — it agrees with the on-model batch and flags the off-model one.

**Caveats.** The clean no-retrain HEK→HEK controls (NoiseFloor, uORF) are *simple* circuits;
GRANT is 2-input bandpass. CHO's one residual excess is on *3-input* complex circuits
(0.047), which has no architecture-matched 3-input HEK batch pair in the DB — closing that
last gap needs a deliberate repeat of a 3-input HEK panel. CHO-complex 0.047 ≈ the 1.5-year
NoiseFloor mean (0.044) and ≈ the GRANT batch swing, so it is *plausibly* still batch, but
that one cell is not yet controlled at matched architecture. Convergence variance compounds
this: the non-KL vs KL base gap (0.031 vs 0.043) is itself as large as the cell-line gap, so
single-model cell-line claims are underpowered.

## Is the similarity real, or a pipeline artefact? Bulk-vs-single-cell audit (2026-06-06)

The batch-control result above is *model-mediated* (eRMSE of the released HEK model). Before
committing to "inter-line variance is within intra-line repeat variance," the worry to kill is
that the **calibration + analysis pipeline manufactures** the similarity by washing out genuine
pop-level differences. This audit is **model-free**: it measures how distinguishable the lines
are with a statistical distance (standardized **energy distance**, pooled-SD units) at each
pipeline stage, raw `.fcs` → calibrated MEFL → dosage-conditioned. Script
`bulk_vs_singlecell.py` → `out/bulk_vs_singlecell/{A1,A2,B1,B2,C}.png` + `summary.json`. All local.

Intra-line floor = HEK→HEK pairs of the **same** circuits, two batches, at **10 d / 6 wk / 1 yr**
(uORF / GRANT / REPEATS, suffix-matched); the 1 yr pair is the time-matched floor (the HEK panel
predates CHO/ARPE by years). A **split-half null** (one population split in two) gives the
estimator's zero floor. Inter-line = HEK vs CHO/ARPE on recipe-identical panel circuits; iPSC
joins the controls comparison only (its circuit names differ).

| signature | inter-line vs HEK (median) | intra HEK→HEK | reading |
|---|---|---|---|
| **bulk pop-level** (controls: CNTL/single-colour) | **0.51** SD | 0.21 SD | lines genuinely differ ~2.4× more between types than between HEK batches → pipeline IS sensitive |
| **conditioned computation** (output \| per-TU dosage), channel-matched | **0.25** SD | 6 wk 0.22 [0.15–0.39] · 1 yr 0.35 [0.21–0.44] | inter-line sits *at the 6 wk floor and below the time-matched 1 yr floor* |
| split-half null (estimator floor) | — | **0.00** | the residual distances are real signal, not finite-sample noise |

Three findings, in order of how much they should move your prior:

1. **The alignment is produced by single-cell dosage conditioning, not by calibration.** On the
   green output, raw→calibrated *increases* the inter-line distance (raw ≈ 0 is a floor artefact:
   the overlapping untransfected mode dominates instrument units). Calibration puts lines on
   absolute MEFL and *exposes* differences; it is the **dosage conditioning** that then removes the
   transfection/pop-level baggage and lands the residual in the HEK batch band. So the similarity
   cannot be a calibration-homogenization artefact — calibration if anything reveals more.
2. **The pipeline demonstrably sees real biology.** Controls diverge strongly and structurally:
   eBFP2-channel expression is the most divergent (~0.6–0.7 decades W1), iPSC cells are smaller
   and bimodal in FSC, ARPE-19 is more granular (SSC tail), iPSC has elevated autofluorescence
   (`A1`). ARPE-19 and iPSC diverge most at the population level; CHO least. A pipeline that
   collapses the *conditioned* computation to the batch floor while still showing all this is
   sensitive, not homogenizing.
3. **Honest caveat — the single-ERN outliers.** The `*_out_1_1` circuits sit *above* the band
   (conditioned 0.5–0.86), but those are exactly the **channel-mismatched** comparisons (their
   only HEK calibrated batch, `2024-04-16`, lacks the MKO2 channel, so conditioning falls back to
   one input) sourced from an old batch. The clean (channel-matched, complex) circuits — bandpass,
   dual/triple-region, cascade, 3R — interleave with the black HEK→HEK points inside the band
   (`B2`). `BPv5_1` is the one channel-matched circuit at the band edge (~0.46).

**Residual confounds not yet closed** (for the weekend audit): (a) the longest *same-circuit,
green-output* HEK pair is 1 yr — no same-circuit floor matched to the full inter-line gap exists
in the DB (would need a deliberate multi-year HEK repeat); (b) energy distance is on the **mean
transfer surface** — distributional/noise differences in p(y\|dosage) are not tested here (the
energy-score machinery would); (c) the single-ERN channel mismatch should be redone against a
HEK batch that measured all four channels.

## The refined answer (n=4 transfer re-investigation, 2026-06-05)

The detailed table further down explores the rich bidirectional *joint* design (two full
lines + a partial). This section answers the simpler question the design was built for,
directly and at proper statistics: train on **HEK + a 5–6 circuit partial of one new line,
nothing else**, n=4 seeds, deterministic eval (`biocomp-eval` runs `seed=0,
disable_variational` — so eval is reproducible, *not* noisy; the apparent "eval variance" in
earlier notes was different model files). Scripts `paper-jobs/train/cell_types/overnight{,2,3}.sh`;
SSOT parser `parse_eval.py`; figures `campaign_plots.py`. Held-out = the new line's `remaining`.

**1. Zero-shot cross-cell-line prediction already works.** With *no* new-line data at all
(`cell_type` falls back to the HEK codebook row, i.e. "predict the new line as HEK") a
HEK-trained BMN predicts a brand-new line at eRMSE ~0.03 — and ~0.007 on simple circuits. The
shared circuit-physics modules transfer across cell types out of the box (`contrast_zeroshot`).

**2. The divergence is line- and architecture-specific.** ARPE-19 is flat (simple 0.026,
complex 0.028 — HEK-like everywhere). CHO splits hard: simple 0.007 (nailed), complex 0.047
(0.04–0.10 per bandpass/triple). "A new line is hard" really means "the *divergent* line's
*complex* multi-input circuits are hard" (`arpe19_3way`, `cho_3way`).

**3. Backbone quality dominates.** Two HEK bases with *identical* cell-type codebooks at
zero-shot: the released, well-trained `hek_base_ctx` zero-shots CHO at 0.031; a from-scratch
4-epoch `hek_base_ctx_kl` at 0.043 (±0.001 over 4 seeds). The gap is the backbone, not the KL
prior on the embedding.

**4. Few-shot from ~6 circuits cannot beat zero-shot, and full fine-tuning HURTS** (n=4, off
the best non-KL backbone, `cho_methods`):

| method | CHO simple | CHO complex |
|---|---|---|
| zero-shot (predict as HEK) | 0.007 | 0.047 |
| **freeze backbone, train cell-type embedding only** | 0.007 | 0.049 |
| full fine-tuning (HEK + partial) | 0.013 | 0.061 |
| scratch (partial only, no HEK) | 0.014 | 0.208 |

Full fine-tuning re-optimizes and *forgets* the well-trained backbone, regressing every model
(any base, partial up-weight to 8×, or +1 complex exemplar in the partial) to a ~0.04 floor
(0.039–0.042) with complex stuck at 0.061 — *worse* than zero-shot. Freezing the backbone and training only the 2-D `cell_type` embedding
*preserves* zero-shot performance but does not improve it: a global per-line offset is too
blunt for architecture-specific divergence, and 6 circuits give no signal to place the row
better than "CHO ≈ HEK". Enriching the partial with one complex bandpass changes nothing
(`cho_enriched`).

**Practical recipe.** For a new cell line at this data scale: use the best HEK backbone
zero-shot. If you must adapt, **freeze** the backbone (full fine-tuning is actively harmful). A
positive few-shot result needs either denser new-line data (especially complex circuits) or a
higher-capacity, architecture-aware adaptation than a single 2-D embedding.

### Figures — `python campaign_plots.py` (reads the roy eval dirs, `$CAMPAIGN_EVAL`)

| panel | shows |
|---|---|
| `contrast_zeroshot` | zero-shot eRMSE ARPE-19 vs CHO × simple/complex — ARPE flat, CHO diverges on complex |
| `cho_3way` / `arpe19_3way` | scratch / transfer / KL-base zero-shot / non-KL-base, split by complexity |
| `cho_methods` | the punchline: zero-shot vs freeze-embed vs full-FT (full-FT forgets, freeze preserves, neither beats zero-shot) |
| `cho_enriched` | +1 complex bandpass in the partial does not rescue sibling complex held-outs |
| `cho_complex_rescue` | every strategy on the CHO complex held-outs in one view |

---

## Earlier bidirectional joint analysis

`data/master.csv` is the single consolidated table behind every claim below: one row per
(model run × evaluated circuit), 2227 rows over 30 runs. Re-pivot it freely.

## Experimental design

A and B are a permutation of (CHO, ARPE-19): **A** = the "fully seen" non-HEK line, **B** =
the held-out line, of which only a 5-circuit `partial` is ever shown. Run both directions
for symmetry. The headline is always **B's `remaining`** (the circuits never trained on).

| level | run prefix | trains on | trainable | tests |
|---|---|---|---|---|
| L1 zero-shot | `base` / `zero_shot` | (HEK base only) | nothing | how wrong is HEK out-of-the-box on a new line |
| L2 backbone | `backbone_hek_<A>` | HEK + **full A** | all | can the HEK↔A contrast make `cell_type` a usable knob |
| L2 embed | `embed_<B>_on_<A>` | freeze backbone, fit **partial B** | codebook row only | does a 2-D embedding shift transfer B |
| L3 joint | `joint_<A>_<B>` | HEK + full A + **partial B** | all | does letting the backbone (not just the embedding) see partial B transfer |

`partial` = 3 `_Y` single-ERN + 2 cascades (`data/cell_types/<line>_partial.yaml`);
`remaining` = the other 10 (`<line>_remaining.yaml`, SSOT = all − partial). Non-HEK lines
are up-weighted (`line_*_weight`, default 0.15) so their few circuits survive ~569 HEK ones.
Jobs: `paper-jobs/train/cell_types/{backbone,embed,joint}.yaml` (+ drivers); selectors:
`paper-jobs/data/cell_types/`.

## `data/master.csv` schema

One row per (run × circuit). **Dimensions:**

| column | meaning |
|---|---|
| `run` | training run name (or `base`/`zero_shot` for L1) |
| `eval_set` | `remaining` (held-out lines) or `hek` (the 549-net HEK corpus) |
| `condition` | `L1_base` / `backbone` / `embed` / `joint` / `joint_bp` |
| `batch` | `main` (lr 0.01) / `lr_sweep` / `multiseed` / `partial_fix` |
| `line_a`, `line_b` | seen / held-out non-HEK line for this run |
| `peak_lr`, `seed` | training hyperparameters |
| `cell_line` | `HEK293FT` / `ARPE19` / `CHO` of the evaluated circuit |
| `circuit`, `arch`, `n_inputs` | recipe name; `single_out`/`cascade`/`dual_region`/`triple`/`bandpass`; 1–3 inducer inputs |
| **`role`** | **the analytical key** (below) |

**`role`** is what each evaluated circuit *was* to its model: `seen_A` (its line fully
trained) · `heldout_B` (only the 5-circuit partial of its line was seen) · `zeroshot_B`
(backbone never saw its line) · `zeroshot` (L1) · `HEK_train` · `leaked_partial` (the one
bandpass moved into the partial in the `joint_bp` experiment). Pairing the **same circuit**
across `seen_A` vs `heldout_B` gives the pure per-circuit *transfer gap*.

**Metrics** (verbatim `stats.json` names, matching `../analysis/data/metrics.csv`):
`ermse_latent` (model RMSE in excess of the per-circuit kernel/noise floor — the headline
metric, lower = better) · `kernel_rmse_latent` (the noise floor itself, a property of the
*data*, model-independent) · `model_rmse_latent` · `*_r_squared_latent` · `grid_*` ·
`ratio_rmse` · `eval_npoints`. Use **`ermse_latent`**, not `ratio_rmse`.

## What the table shows

**1. No cross-cell-type compromise — HEK improves.** On the HEK corpus (`eval_set=hek`):
L1 base 0.0219 → backbone (HEK+CHO) 0.0142 → joint 0.0140 (−35%). Adding a second cell
line makes HEK *better*, not worse; the shared modules hold multiple lines at once.

**2. The seen line learns strongly.** `role=seen_A`: backbone 0.0119, joint 0.0134 (vs L1
zero-shot 0.026–0.031 per line). The `cell_type` mechanism genuinely fits each seen line.

**3. Few-shot transfer is real but asymmetric** (5-seed `multiseed`, joint @ peak_lr 0.005;
L1 per line: ARPE-19 0.0260, CHO 0.0309):

| direction | held-out | mean ± std | vs L1 |
|---|---|---|---|
| CHO → ARPE-19 | ARPE-19 | **0.0223 ± 0.0016** | **−15% (all 5 seeds win)** |
| ARPE-19 → CHO | CHO | 0.0384 ± 0.0073 | +24% (σ ~5×; one seed wins, one loses) |

So → ARPE-19 is a robust win; → CHO is high-variance and on-average a loss. The asymmetry
is about *reliability*, not a clean directional law.

**4. The failure is localized to CHO × complex circuits** — the crown-jewel pivot, the
same circuit's `ermse_latent` when `seen_A` vs `heldout_B` (joint @0.005, seed-averaged):

| circuit group | seen_A | held-out | gap |
|---|---|---|---|
| **CHO, complex (3-input bandpass/triple/dual-region)** | 0.010–0.029 | 0.040–0.078 | **+0.030…+0.061** |
| ARPE-19, complex (3-input) | 0.004–0.027 | 0.004–0.041 | +0.000…+0.020 |
| both lines, simple (2-input out / DRv2) | 0.005–0.012 | 0.010–0.033 | +0.004…+0.009 |

`seen_A` is uniformly low everywhere (the model *can* fit any of these given data). The gap
explodes in exactly one cell: **CHO × complex-3-input.** ARPE-19's complex circuits and
CHO's simple circuits both transfer fine. "CHO is hard" really means "CHO's complex
multi-input circuits don't transfer."

**5. CHO's complex data is also noisier.** Same architecture, CHO vs ARPE-19
`kernel_rmse_latent` (the noise floor): e.g. BPBLTRv1_7 0.059 vs 0.017, DRBLTRv1_3 0.078 vs
0.052. Two compounding factors on those circuits: noisier ground truth *and* genuine
transfer failure (the eRMSE excess is above the noise floor).

**6. embed-only preserves A but does not transfer.** Once the codebook-retention fix is in
(see provenance), `embed_<B>_on_<A>` keeps line A at its backbone value but leaves held-out
B at ≈ the backbone (no improvement): a 2-D embedding shift is too blunt to carry
circuit-specific cell-type behavior. Only `joint` ever beats zero-shot.

**7. Partial-set fix (`joint_bp`, single seed, exploratory).** Adding one bandpass
(BPBLTRv1_7) to the CHO partial helped 3 held-out complex circuits (3Rv1_1, DRBLTRv1_3,
BPv5_1) and hurt 2 (BPv3_3, BPBLTRv1_10); every delta is within the seed-to-seed noise
(σ≈0.007). Inconclusive at one seed — one exemplar does not robustly rescue CHO-complex.

## Figures

`python make_plots.py` rebuilds four standalone panels in `out/` (PNG + vector PDF), each
straight off `data/master.csv` and matching a finding above:

| panel | shows | finding |
|---|---|---|
| `1_transfer_gap` | per-circuit eRMSE when its line was seen vs held out; points ride the diagonal except a CHO 3-input cluster that lifts off into the "transfer fails" half | 4 |
| `2_few_shot` | 5-seed held-out eRMSE both directions against the zero-shot line; CHO→ARPE-19 sits entirely below (5/5 win), ARPE-19→CHO straddles with ~5× the spread | 3 |
| `3_ladder` | eRMSE across zero-shot → backbone → joint for the HEK corpus, the seen line, and the held-out line; HEK only improves, the seen line is learned, the held-out line is rescued only at joint | 1, 2, 6 |
| `4_decomposition` | the six complex circuits shared by both lines, CHO vs ARPE-19, split into the data noise floor (kernel RMSE) and the model excess (eRMSE); every dumbbell points the same way — CHO is worse on both | 4, 5 |

## Provenance / regenerating the table

Predictions are produced on the GPU server (`roy`) by the cell-type jobs and evaluated with
`biocomp-eval --stats-only --skip-plots`:

```bash
# 1. produce the runs (examples; see paper-jobs/train/cell_types/README.md)
paper-jobs/deploy/roy run --no-tty -- bash paper-jobs/train/cell_types/run_multiseed.sh 0.005 1 2 3 4 5
paper-jobs/deploy/roy run --no-tty -- bash paper-jobs/train/cell_types/eval_on.sh hek --base backbone_hek_cho joint_cho_arpe19_lr0p005

# 2. pull the per-model stats locally
rsync -az roy:/home/jean/bc_training_runs/cell_types/{eval,eval_remaining,eval_hek}/ /tmp/<...>/

# 3. rebuild the table (reads the synced eval dirs; OUT overrides the destination)
OUT=paper-jobs/figures/fig5/celltype/data/master.csv python paper-jobs/figures/fig5/celltype/build_master_table.py
```

`build_master_table.py` also prints the three headline pivots above.
`aggregate_multiseed.py <eval_remaining_dir>` prints the per-direction error bars (finding 3).
Predictions live only on roy (not in the repo), exactly like `../analysis/` depends on the
generalization prediction tree.

## Background

Core mechanism + the embed-only warm-start fix that made finding 6 measurable:
`biocomp/context.py` (`union_context_values`, `make_codebook_freeze_hook`),
`biocomptools/run_training.py`. Study design + gotchas:
`paper-jobs/train/cell_types/README.md`, `paper-jobs/data/cell_types/README.md`.
