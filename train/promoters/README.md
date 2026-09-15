# Promoter x cell-line model

Trains a model on **everything**: the full HEK topology library, the ARPE-19 / CHO cell-line
panels, and the 2026-07-12 multi-promoter panel. The point is the last one. It is the only
data with a promoter other than hEF1a, so it alone shapes 3 of the 4 rows of the `tc_rate`
code book, and the resulting model is the first with **both** learned embedding spaces
populated:

| space | parameter | rows |
|---|---|---|
| promoters | `shared/quantization/values/tc_rate` | hEF1a, CAG, hPGK, UbC |
| cell lines | `shared/context/cell_type/codebook_means` | HEK293FT, ARPE19, CHO |

That is point 1 of `todo/promoter_analysis.md`: *"how promoters shape the transcription
function"*. The figure that reads it out is
[`special_study/promoters/transcription_by_line.yaml`](../../special_study/promoters/transcription_by_line.yaml)
(point 2, *"how promoter behaviour differs across cell lines"*, was answered model-free in
`special_study/promoters/`).

---

## What actually blocked this (2026-08-18)

`data/promoters/README.md` used to say that adding promoters means growing
`PART_EMBEDDINGS["tc_rate"].available_parts`, which would trip the shape assert in
`nodes/transform.py` for **every** existing pickle. That is not where a training run's code
book comes from, and the claim has been corrected.

The code book is sized by the **compute config's** `quantization_names`, which
`training_configs/base.yaml` hardcoded as `["hEF1a"]` (exactly as it hardcodes 9 uORFs while
`PART_EMBEDDINGS` lists 13). `PART_EMBEDDINGS` only supplies the promoter -> `tc_rate`
category mapping and the default part; both already work, and the parts DB already carries
CAG / hPGK / UbC. Verified end to end:

```
recipe 2026-07-12_..._hPGK_CasE_1_1 -> network edges carry tc_rate ('hEF1a',) and ('hPGK',)
ComputeStack.init, quantization_names ["hEF1a"]                -> ValueError: 'hPGK' is not in list
ComputeStack.init, ["hEF1a","CAG","hPGK","UbC"]                -> OK, tc qvalues (4, rate_dim)
```

So the whole unlock is one knob. `base.yaml` now declares `!set_default promoter_names:
[hEF1a]` and feeds it to `transcription` + `inv_transcription`; every existing job still
resolves to `['hEF1a']` and every existing pickle is untouched (each stores its own
`quantization_names`). This job sets `!define promoter_names: [hEF1a, CAG, hPGK, UbC]`.

**No biocomp code change was needed.** Training from scratch also sidesteps the one thing
that *would* need new code: warm-starting `SMLcLblLbrN` would require a `grow_part_codebook`
(the `tc_rate` analogue of `context.grow_context_codebook`) plus a compat path for old
pickles, and from-scratch matches the `train/celltype_generalization` precedent.

## The two arms

Both run, sequentially, 2 replicates each (best-of-2 released).

| arm | promoter data | networks | question |
|---|---|---|---|
| `full` | all 45 | 624 | the best promoter + cell-line embedding |
| `heldout` | 39 (minus the two 3-input composites) | 618 | does the tc_rate embedding **generalize** to an unseen composition? |

`heldout` holds back `3Rv1_1_Prom` and `BPv3_3_Prom` in all three lines
(`data/promoters/heldout.yaml`, 6 networks). They compose three promoters with three ERNs,
so predicting them from the singles + the promoter-strength control is the real test.

## Training set

One union, three sources, each on its own weight knob (`start.yaml`):

| source | networks | weight |
|---|---|---|
| `train/generalization/conditions/SMLcLblLbrN.yaml` | 549 | 1.0 (its own; the condition resolves to 1.0/dataset) |
| `data/cell_types/{arpe19,cho}_all.yaml` | 15 + 15 | `line_weight`, default 1.0 |
| `data/promoters/{all,heldin}.yaml` | 45 / 39 | `promoter_weight`, default 1.0 |

Weight 1.0 everywhere puts each extra network on the same footing as a HEK one, so the
promoter panel is ~7 % of samples. `train/celltype_generalization` found higher anchor
weights helped ARPE-19 slightly and did nothing for CHO, so 1.0 is the defensible default;
`++promoter_weight=5.0` is there if the promoter rows come out under-trained.

`2026-07-29_HEK` and `2026-06-04_ARPE19v2` are deliberately **not** in the corpus.
`ARPE19v2` is the only within-line reproducibility floor there is - training on it would
spend it.

## Run

```bash
paper-jobs/deploy/roy preflight        # ssh + conda + GPU + DB
paper-jobs/deploy/roy sync             # push the local working tree
paper-jobs/deploy/roy check            # imports + jax.devices() + a selector resolves
paper-jobs/deploy/roy run -- broodmon +paper-jobs/train/promoters/run.yaml
```

Single arm, for debugging:

```bash
biocomp-train +paper-jobs/train/promoters/start.yaml ++arm=full    ++seed=1
biocomp-train +paper-jobs/train/promoters/start.yaml ++arm=heldout ++seed=1
```

Output: `$BIOCOMP_ROOT/Training/raw/promoters/**promoters**/<DATE>-<arm>-000/`. The doubled
segment is real: `biocomp-train` nests a directory named after `experiment_name` under
`--base-dir`. `run.yaml`'s resume check (`generalization/train_if_needed.sh`) is pointed at
that nested `run_root`, not at `--base-dir` — aimed one level too high it would never see a
finished run, and every re-launch would retrain from scratch. (`train/generalization/run.yaml`
still has it aimed at `--base-dir`; its README's output path is likewise one level short.)

## Evaluate

**`--eval-datasets` takes a DIRECTORY**, not a file: `run_eval._load_ground_truth` does
`Path(dir).glob("*.yaml")`. Passing `data/promoters/heldout.yaml` matches nothing, and the run
still exits 0 after writing `stats.json` for **0 networks** — it looks like a success. That is
why `data/promoters/eval_heldout/` exists (a thin include of `heldout.yaml`, same trick as
`data/cell_types/remaining/`). Always check the network count in the output.

```bash
# the held-out composites, predicted by the arm that never saw them (the headline number)
biocomp-eval --model-paths paper-jobs/models/promoters/heldout.bestmodel.pickle \
  --eval-datasets paper-jobs/data/promoters/eval_heldout \
  --stats-only --skip-plots --device gpu -o <out>

# same networks under the `full` arm = the in-sample reference
biocomp-eval --model-paths paper-jobs/models/promoters/full.bestmodel.pickle \
  --eval-datasets paper-jobs/data/promoters/eval_heldout ... -o <out>

# HEK regression check: adding promoters must not cost HEK accuracy
biocomp-eval --model-paths paper-jobs/models/promoters/full.bestmodel.pickle \
  --eval-datasets paper-jobs/data/basic_sets ... -o <out>
```

`grid_rmse` per entry of `stats.json["networks"]` is the pred gRMSE, the same ruler as
everywhere else in the paper. Read it against the cross-line numbers already measured
model-free in `special_study/promoters/README.md` (0.032-0.035 between lines, ~0.019
within-line floor).

## Then plot

The full set actually rendered for the 2026-08-27 models (`RUN=$BIOCOMP_ROOT/Training/raw/promoters/promoters`):

```bash
# the headline: per-line inner nodes + BOTH code books, with training trajectories
jeanplot +paper-jobs/special_study/promoters/transcription_by_line.yaml \
         ++history_dir="$RUN/20260827-full-000"
jeanplot +paper-jobs/special_study/promoters/transcription_by_line.yaml ++arm=heldout \
         ++history_dir="$RUN/20260827-heldout-000"
# complete inner nodes (all rows) for the full arm; same history_dir knob
jeanplot +paper-jobs/figures/fig5/innernodes.yaml \
         ++model_path=paper-jobs/models/promoters/full.bestmodel.pickle \
         ++history_dir="$RUN/20260827-full-000"
# model-free companions (unaffected by the model, but re-run after the parts fix)
jeanplot +paper-jobs/figures/fig1/promoter_sweep.yaml
jeanplot +paper-jobs/special_study/promoters/crossline_recap.yaml
jeanplot +paper-jobs/plot/jobs/distance_matrix.yaml -d paper-jobs/data/promoters/all.yaml \
         -o "$BIOCOMP_ROOT/Plots/tables/promoters"
# the promoter-strength table above
python biocomp-devbook/claude/promoter_strength.py paper-jobs/models/promoters/full.bestmodel.pickle
```

Three rows of inner nodes, one per cell line, each drawing DNA -> mRNA once per promoter,
plus a final row with both code books. Two changes made this possible and are worth knowing:

- **`InnerNodesPanel` was broken for every context-trained model.** `InnerNodesFigure._apply`
  never passed `context_vector`, so a model whose shared MLPs are sized `base +
  total_context_dim` got `base` inputs: `AssertionError: In NN/fwd_tc/inner/l0: (6, 48) !=
  (4, 48)`. It only ever worked because `models/generalization/*` are context-free. Fixed,
  and the fix is also where the per-line conditioning lives (`cell_type` on the panel stamps
  the probe recipes, `_context` asserts the probes share one code book row).
- **`_build_transcription`** is the twin of `_build_translation`: one probe network per
  promoter, so the transcription strip becomes one curve per promoter plus the promoter
  embedding scatter. It returns nothing for a single-promoter model, so every existing
  figure is unchanged.

## Caveats

- **The mNeonGreen mislabel is FIXED (2026-08-24).** The `hPGK_mNG` / `All_Promoters`
  recipes drove mNeonGreen from a TU recorded as hEF1a; it is really hPGK, now carried by a
  new part `L1.ST1-2_hPGK_mNeonGreen` (`data/promoters/README.md`). That moved 18 `tc_rate`
  edges onto hPGK, taking it from 12 to 30 and level with CAG (30) / UbC (33), so the old
  "hPGK is thin" caveat is gone at the source. Both arms were retrained from scratch against
  the corrected parts-db — see *Result (2026-08-27)*; the 2026-08-19 numbers are folded away
  under it purely as the before-picture. Anything quoting hPGK 0.60 / 0.82, CAG 1.33 or a
  "37 % swing" is pre-fix.
- **`All_Promoters` IS in the training set.** The plot-side `filter_compatible` drops it
  from the topology tables (4 co-transfected reporters, no ERN), but it loads cleanly for
  training - 4 one-input networks per line, `X.shape[1] == nb_inputs` for all of them - and
  it is the purest promoter-strength signal available, all four promoters in one cell.
- **One seed per arm** (2 replicates within it). The generalization sweep found seeds land
  within 1e-4-1e-3 of each other, so best-of-2 is a cheap guard, not a real seed study.
- The `cell_type` code book gets its ARPE19 / CHO rows from 30 networks each; that is the
  same regime as `train/cell_types`, where the embedding was already shown to be usable.

## Recording embedding trajectories

The embedding scatters can draw each row's **training path** (`x` = init, line, `o` = final)
instead of just its final dot, which is what shows *how* the promoters separate. That needs
the run to persist its parameters, so `start.yaml` sets:

```yaml
!set_default params_interval: 2      # 0 = off
write_policy: !biocomptools.write_policy.WritePolicy
  params_interval: ${params_interval}
  never_save: [opt_state, apply_aux]
```

Two things are worth knowing, because both were silently broken before 2026-08-26:

- **`params_interval` was unreachable.** `defer_sync` only materialises `latest_params` at a
  sync point (epoch boundaries, or when a logger asks), and the writer was not allowed to ask
  — so params were stored only if the interval happened to divide the epoch length. It does
  not here (85 steps/epoch vs the default interval of 100), so **no run before this ever
  stored a parameter**, and `history_dir` silently drew nothing. `LoggerDispatcher.needs_params_sync`
  now counts the step writer as a params consumer.
- **The reader took replicate 0.** A run stacks both replicates on one leading axis, but the
  released model is best-of-2 — `full` was replicate 1. Reading rep 0 drew a path ending
  nowhere near the dot. The loader now follows `metadata["replicate_number"]`.

`opt_state` / `apply_aux` share the one interval knob and are much larger, so they are
excluded; nothing here resumes a run. A snapshot is ~0.6 MB over this training set, so
interval 2 costs ~0.3 GB per arm for ~170 points.

Then pass the run directory (the one holding `run_history.db`) to the figure:

```bash
jeanplot +paper-jobs/special_study/promoters/transcription_by_line.yaml \
  ++model_path=<pickle> ++history_dir="$BIOCOMP_ROOT/Training/raw/promoters/promoters/<run>"
```

A run trained without the knob is not an error: the loader logs that the DB holds no
`latest_params` and the figure falls back to final positions only.

## Result (2026-08-27, corrected parts-db)

Both arms retrained on roy against the fixed parts-db, 35.5 min total (`full` 17m44s,
`heldout` 17m49s, 2 replicates each, best-of-2 released), with `params_interval: 2` so both
runs carry 170 embedding-trajectory points. Training losses **0.00387 / 0.00389**, slightly
better than the pre-fix 0.00399 / 0.00400 and still on the 63-condition generalization
median (~0.003). Released flat as `paper-jobs/models/promoters/{full,heldout}.bestmodel.pickle`
(`petureleas-clockereductur-thesounderohy` / `togenousnessionso-thathereadi-deutermito`).

### Promoter strength is large; the cell line barely touches it

Mean transcription-node output (DNA -> mRNA), `full` arm. Method is pinned in
`biocomp-devbook/claude/promoter_strength.py` (input 0.05..1.0, 100 points) — the mean is
sensitive to that window, so it is fixed there to keep retrains comparable:

| | hEF1a | CAG | hPGK | UbC |
|---|---|---|---|---|
| HEK293FT | 0.582 | 0.689 | 0.369 | 0.259 |
| ARPE-19 | 0.582 | 0.696 | 0.369 | 0.259 |
| CHO | 0.582 | 0.674 | 0.370 | 0.260 |
| **relative to hEF1a** | **1.00** | **1.18** | **0.63** | **0.44** |

The learned ordering is **CAG > hEF1a > hPGK > UbC**, spanning **2.7x** end to end. The
cell-line spread on the same node is **2.6 %** of the HEK value at most. So at the
transcription module the promoter effect is ~50-100x the cell-line effect, and it is
essentially the same in all three lines — unchanged in kind by the mislabel fix, which is
the reassuring part: the headline claim never depended on the bad label.

That is the mechanistic companion to the model-free point-2 result: swapping promoters does
not change cross-cell-line divergence (`special_study/promoters/`) *because* what the
promoters do to transcription is itself cell-line-independent.

### The held-out composites

Pred gRMSE on the two three-input composites in all three lines (`data/promoters/eval_heldout/`):

| held-out network | `heldout` arm (never saw it) | `full` arm (trained on it) |
|---|---|---|
| ARPE-19 3Rv1_1_Prom | 0.056 | 0.043 |
| ARPE-19 BPv3_3_Prom | 0.075 | 0.053 |
| CHO 3Rv1_1_Prom | 0.070 | 0.049 |
| CHO BPv3_3_Prom | 0.088 | 0.059 |
| HEK 3Rv1_1_Prom | 0.072 | 0.059 |
| HEK BPv3_3_Prom | 0.122 | 0.090 |
| **mean** | **0.080** | **0.059** |

So the promoter embedding transfers to an unseen composition at a **1.37x** penalty over
in-sample. The test is real: nothing in the training set combines two non-hEF1a promoters
*with* ERNs. A promoter is seen either alongside ERNs one-at-a-time (the three
`<prom>_<ERN>_1_1` circuits, always against hEF1a) or several-at-once with no ERN
(`All_Promoters`); the composites need both at once. `BPv3_3_Prom` stays worse than
`3Rv1_1_Prom` in both arms and HEK stays the worst line — a bandpass topology effect, not a
promoter one.

### full vs heldout: the hPGK instability is resolved

This was the sharpest symptom of the mislabel. Promoter strength relative to hEF1a, HEK:

| arm | hEF1a | CAG | hPGK | UbC |
|---|---|---|---|---|
| `full` | 1.00 | 1.18 | **0.63** | 0.44 |
| `heldout` | 1.00 | 1.18 | **0.57** | 0.39 |

hPGK now moves **9.5 %** between arms, down from **37 %** pre-fix (0.596 vs 0.818). In raw
node output the agreement is better still — hPGK reads 0.369 (`full`) vs 0.372 (`heldout`),
0.8 % apart, and CAG is identical. The residual ratio movement is not hPGK: **hEF1a itself**
shifts ~12 % between arms (0.582 vs 0.652), a global gain on the transcription node that
downstream modules absorb, and every ratio inherits it. Read ratios within an arm, and raw
means across arms.

So the diagnosis in `data/promoters/README.md` was right: hPGK was unstable because its
reporter pair had been fed to the model as hEF1a, and giving it back its 18 edges pins it.

**Do not compare raw code book coordinates across models.** An embedding is identified only
up to rotation, reflection and scale. What *is* comparable is the induced function (the
tables above) and the relative scale of the two spaces: in `full` the promoters spread over
~7 units against ~1.1 for the cell lines, i.e. the promoter space is several times the
cell-line space, with hEF1a near the origin and HEK293FT between ARPE-19 and CHO. That
ordering is the robust part, and it survives the retrain.

<details>
<summary>Result (2026-08-19, PRE-mislabel-fix — superseded, kept for provenance)</summary>


Both arms trained on roy in 37 min total (`full` 18m56s, `heldout` 17m48s, 2 replicates each,
best-of-2 released). Training losses **0.0039 / 0.0040**, i.e. right on the 63-condition
generalization median (~0.003), so both converged normally. Released models are shipped flat
in `paper-jobs/models/promoters/{full,heldout}.bestmodel.pickle` (0.3 MB each).

**Promoter strength is large; the cell line barely touches it**

Mean transcription-node output (DNA -> mRNA) over its input range, per promoter, per line:

| | hEF1a | CAG | hPGK | UbC |
|---|---|---|---|---|
| HEK293FT | 0.546 | 0.723 | 0.326 | 0.261 |
| ARPE-19 | 0.546 | 0.729 | 0.326 | 0.260 |
| CHO | 0.546 | 0.711 | 0.327 | 0.263 |
| **relative to hEF1a** | **1.00** | **1.33** | **0.60** | **0.48** |

The learned ordering is **CAG > hEF1a > hPGK > UbC**, spanning **2.8x** end to end. The
cell-line spread on the same node is **0.1-2.4 %** of the HEK value. So at the transcription
module the promoter effect is ~100x the cell-line effect, and it is essentially the same in
all three lines.

That is the mechanistic companion to the model-free point-2 result: swapping promoters does
not change cross-cell-line divergence (`special_study/promoters/`) *because* what the
promoters do to transcription is itself cell-line-independent.

The two code books say the same thing geometrically. Promoters spread over ~+-3.5 in
embedding space with hEF1a isolated near the origin and CAG far out on dim 1; the three cell
lines span only ~+-0.7 and lie essentially on a single axis, HEK293FT between ARPE-19 and CHO.

**Caveat**: this reads ONE module. `cell_type` conditions every shared MLP, so the cell-line
effect on a whole circuit is larger than its effect on transcription alone - which is exactly
what the fig5 reproducibility ladder measures.

**The held-out composites**

Pred gRMSE on the two three-input composites in all three lines (`data/promoters/eval_heldout/`):

| held-out network | `heldout` arm (never saw it) | `full` arm (trained on it) |
|---|---|---|
| ARPE-19 3Rv1_1_Prom | 0.057 | 0.046 |
| ARPE-19 BPv3_3_Prom | 0.086 | 0.052 |
| CHO 3Rv1_1_Prom | 0.067 | 0.054 |
| CHO BPv3_3_Prom | 0.094 | 0.058 |
| HEK 3Rv1_1_Prom | 0.072 | 0.062 |
| HEK BPv3_3_Prom | 0.120 | 0.076 |
| **mean** | **0.083** | **0.058** |

So the promoter embedding **does** transfer to an unseen composition, at a **1.42x** penalty
over in-sample. Read it honestly: 0.083 is ~4x the within-line reproducibility floor (0.019)
and ~2.5x the cross-line distance (0.032-0.035), so this is real generalization but not
"as good as a repeat". For scale, the `celltype_generalization` sweep's held-out complex
architectures sat at 0.059-0.075, so these promoter composites are slightly harder - expected,
since they are the hardest class (3 inputs, 3 ERNs, 3 promoters) and the arm that predicts
them saw hPGK on only 3 edges.

`BPv3_3_Prom` is consistently worse than `3Rv1_1_Prom` in both arms, and HEK is the worst line
in both - a bandpass topology effect, not a promoter one.

**full vs heldout: what the two arms agree on**

Comparing the two arms is the cheapest test of which parts of the answer are data-driven and
which are wishful. Promoter strength relative to hEF1a, HEK context:

| arm | hEF1a | CAG | hPGK | UbC |
|---|---|---|---|---|
| `full` | 1.000 | 1.325 | **0.596** | 0.478 |
| `heldout` | 1.000 | 1.310 | **0.818** | 0.477 |

CAG and UbC reproduce to within ~1 %. **hPGK moves by 37 %**, which is exactly the promoter
the data is thinnest on (12 `tc_rate` edges in `full`, 3 in `heldout`). Treat CAG and UbC as
measured and **hPGK as provisional**.

That instability now has a diagnosis rather than an excuse: hPGK is thin only because
`L1.ST1-2_mNeonGreen` is recorded as hEF1a (see the first caveat). Its reporter pair, the one
piece of data that would pin it down, was fed to the model as hEF1a. So the 0.596 / 0.818
disagreement is the model reporting that it never saw enough hPGK, and the retrain is what
resolves it. The independent, model-free ranking in `figures/fig1/promoter_sweep.yaml` puts
hPGK between CAG and UbC, consistent with both arms' ordering if not their magnitude.

**Do not compare raw code book coordinates across models.** An embedding is identified only
up to rotation, reflection and scale, and the two arms exercise that freedom: `full` spreads
the promoters over both dims (CAG at (-2.7, 2.9)), `heldout` collapses them onto essentially
one axis (CAG +4.2, UbC -4.3, everything else near dim 1 = 0). The cell-line rows likewise
flip sign between arms. What *is* comparable is the induced function (the table above) and the
relative scale of the two spaces:

| arm | promoter spread | cell-line spread | ratio |
|---|---|---|---|
| `full` | 4.08 | 1.09 | 3.8x |
| `heldout` | 8.54 | 0.97 | 8.8x |

Both arms put the promoter space several times larger than the cell-line space, and in both
HEK293FT sits near the origin between ARPE-19 and CHO. That ordering is the robust part.

</details>

## Pre-flight already done (2026-08-18, locally)

Both arms were resolved and their real compute stacks built + initialised on this laptop, so
the roy launch is not the first time any of this runs:

```
arm=full     624 networks   0 X/nb_inputs mismatches   tc_rate edges {hEF1a 2824, CAG 30, UbC 33, hPGK 12}
arm=heldout  618 networks   0 X/nb_inputs mismatches   tc_rate edges {hEF1a 2794, CAG 21, UbC 21, hPGK  3}

stack.init ->  tc_rate code book (4, 2)      <- 4 promoters, 2-D so it plots as a space
               cell_type codebook (3, 2)     <- HEK293FT / ARPE19 / CHO
               NN/fwd_tc/inner/l0/w (6, 48)  <- base 4 + context 2, i.e. context is active
```

### DB fix this needed

`build_data_manager` died on the HEK library with
`Data file .../2025-04-03_NoiseFloorV2-2c/data/calibrated/final-C7JKSHXIE34AK/NoiseFloor_1_1.parquet
not found`. That calibration folder was renamed `final-` -> `final_satfix-` (the calibrie
lincomp saturated-channel fix) and the pre-rename rows stayed in the DB. They sort FIRST in
`get_best_datafile` (equal priority, `-` < `_`), so `12_Ratios_2C_ratios` — and therefore
**every generalization condition containing the N class** — has been broken since that
rename, not just this job.

Fixed by dropping the 10 dead rows (`biocomp-devbook/claude/tmp/fix_dead_datafiles.py`;
nothing referenced them, and it writes an undo `.sql` beside the DB). The DB is
Dropbox-synced, so roy picks the fix up automatically. Re-run the script after any
calibration re-run that renames a folder:

```bash
python biocomp-devbook/claude/tmp/fix_dead_datafiles.py            # dry run
python biocomp-devbook/claude/tmp/fix_dead_datafiles.py --apply
```
