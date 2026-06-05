# `figures/fig5/celltype/`: generalization to cell types (HEK → ARPE-19 / CHO)

Fig 5 shows the BMN's learned process modules generalizing across **circuit
architectures** within HEK. This sub-analysis asks the next question: do those shared
modules also generalize across **cell types**? A model trained on the full HEK corpus
plus a handful of circuits from a new line (ARPE-19 or CHO): can it predict that line's
*unseen* architectures better than blind HEK zero-shot?

The cell-type axis is one categorical `cell_type` context embedding (a 2-D variational
codebook row per line) concatenated onto every MLP input (`biocomp/context.py`). Adding a
line costs one codebook row; the shared modules are otherwise unchanged.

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
