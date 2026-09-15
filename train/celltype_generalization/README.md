# Cell-line generalization sweep (HEK class data × OTHER-line anchors)

Measures how much HEK topology-class data helps a model generalize to an **OTHER** cell
line (ARPE-19 or CHO) when the only OTHER measurements are a handful of single-node
circuits. For each OTHER line we collect **pred gRMSE per network** on the full line, from
three model arms:

| Arm | Trains on | Count / line | Source |
|---|---|---|---|
| **A** OTHER-only | the 6 OTHER single-node anchors alone | 1 | trained here (`hek_condition=none`) |
| **B** anchors + HEK combo | the 6 anchors **+** one of the 31 HEK class combinations | 31 | trained here |
| **C** HEK-only combo | the 31 HEK class combinations, **no** OTHER data | 31 | **reused** — `models/generalization/<COND>.bestmodel.pickle` |

So this sweep trains **2 lines × (1 + 31) = 64 conditions** (3 replicates each, best-of-3).
Arm C is *not* retrained — those are the existing generalization models, scored on the
OTHER lines by the separate eval pass.

## The 31 HEK class combinations

The 5 atomic groups are `{N+S, M, Lc, Lbl, Lbr}` (single-ERN `S` and no-sequestron `N` are
treated as one group), giving `2⁵−1 = 31` non-empty combinations. Each maps to an existing
`train/generalization/conditions/<COND>.yaml`: the 15 combos with neither S nor N
(`M … MLcLblLbr`) and the 16 where S and N co-occur (`SN … SMLcLblLbrN`). Reusing the
condition files makes Arm B's HEK portion **byte-identical** to what produced Arm C.

## Single-node anchors

`data/cell_types/{line}_single.yaml` = the 6 single-ERN circuits per line: the 3 main
`*_out_1_1` (CasE/Csy4/Pgu) + the 3 eYFP `_Y` singles. These are the *only* OTHER-stamped
data, so they alone define the OTHER `cell_type` codebook row; the HEK combo trains the
shared backbone. In Arm B they carry per-circuit weight `anchor_weight` (default **0.15**,
the cell-type-study convention — `joint.yaml`). NB: the generalization condition files
resolve to **weight 1.0 per HEK dataset** (their `dataweight` defines are shadowed by the
topology-class `dataweight: 1.0`), so 0.15 is light relative to each HEK dataset, but the
anchors still fully determine the OTHER embedding.

## Layout

```
start.yaml   per-condition entry: knobs line {arpe19|cho} + hek_condition {none | <COND>}
run.yaml     broodmon sweep — 64 conditions, resume-aware (reuses generalization/train_if_needed.sh)
README.md
```
Training is **from scratch** (no warm-start), same budget/loss as `train/generalization`
(`regression-layerinfo`, rate_dim=2, epochs=4, nbatches=2048, nreplicates=3), so Arm B vs
Arm C is apples-to-apples. `cell_type` is data-driven: Arm A → 1-row `{OTHER}` codebook,
Arm B → 2-row `{HEK293FT, OTHER}`.

## Running (on a synced roy — `paper-jobs/deploy/roy sync`)

```bash
# Full sweep
paper-jobs/deploy/roy run -- broodmon +paper-jobs/train/celltype_generalization/run.yaml

# Single condition (debug)
biocomp-train +paper-jobs/train/celltype_generalization/start.yaml ++line=cho ++hek_condition=M ++seed=1   # Arm B
biocomp-train +paper-jobs/train/celltype_generalization/start.yaml ++line=cho ++hek_condition=none ++seed=1 # Arm A
```

Output: `$BIOCOMP_ROOT/Training/raw/celltype_generalization/<DATE>-<line>__<cond>-000/`.

## Evaluation

Score every model (Arm A/B best-of-3 + Arm C) per-network on the full OTHER line with
`biocomp-eval --stats-only` (the `grid_rmse` field in each `stats.json` is the pred gRMSE):

```bash
biocomp-eval --model-paths <pickle> --eval-datasets paper-jobs/data/cell_types/eval_full_cho     --stats-only --skip-plots --device gpu -o <out>
biocomp-eval --model-paths <pickle> --eval-datasets paper-jobs/data/cell_types/eval_full_arpe19  --stats-only --skip-plots --device gpu -o <out>
```

`eval_full_arpe19/` includes both ARPE-19 batches (2026-05-25 + 2026-06-04_ARPE19v2); the
two batches are pooled **per architecture** at aggregation time ("virtually merged"). CHO is
a single batch. Aggregation collates `grid_rmse` into a model × network table per line.

### Run it (eval is LOCAL — roy's DB lacks the ARPE-19 v2 batch)

`eval_all.sh` is env-driven, so after pulling the trained bestmodels from roy, run everything
on a machine whose DB has v2 (the local one):

```bash
rsync -az --include='*/' --include='*.bestmodel.pickle' --exclude='*' \
  'roy:$BIOCOMP_ROOT/Training/raw/celltype_generalization/celltype_generalization/' <local_mirror>/
export JAX_COMPILATION_CACHE_DIR=<cache>          # so the 126 evals compile the stack once, not per call
RUNROOT=<local_mirror> DEVICE=cpu EVALROOT=<eval> bash eval_all.sh both
python aggregate_grmse.py --eval-root <eval> --out-dir results
```

### Results (`results/`, 2026-06-25/26)

`grmse_long.csv` (every line×arm×cond×model×network grid_rmse + ermse_latent), per-line
`grmse_pivot_{cho,arpe19}.csv` (15 architectures × **125 models** = A + B at w∈{0.15,1.0,5.0} +
C, ARPE batches merged), `grmse_summary.csv`, and `weight_comparison.csv` (held-out complex
gRMSE by anchor weight).

Headline (mean pred gRMSE over the 9 held-out complex architectures, **median / best over the
31 HEK combos**, lower = better):

| | Arm A (anchors only) | Arm C (HEK-only, zero-shot) | Arm B w=0.15 | Arm B w=1.0 | Arm B w=5.0 |
|---|---|---|---|---|---|
| CHO     | 0.114 | 0.070 / 0.044 | 0.075 / 0.047 | 0.074 / 0.048 | 0.071 / 0.047 |
| ARPE-19 | 0.252 | 0.061 / 0.034 | 0.063 / 0.036 | 0.060 / 0.035 | **0.059 / 0.032** |

**Conclusions:**
1. HEK architectural diversity drives cross-line generalization. Anchors-only (Arm A) is far
   worse; zero-shot HEK (Arm C) is already near the reproducibility floor. Worst combos are
   `SN` (least diversity).
2. **The OTHER anchors barely help, and only at high weight on the more HEK-like line.** On
   ARPE-19 the benefit grows with anchor weight (median 0.063→0.060→0.059 as w 0.15→1.0→5.0,
   crossing below zero-shot 0.061; best 0.032 at w=5.0 beats zero-shot 0.034). On CHO it stays
   ≈ zero-shot at every weight (0.071–0.075 vs 0.070). The gains are small (~few %, near the
   noise floor), so the honest statement is "a HEK-trained model transfers zero-shot to a new
   line; a handful of single-node measurements add at most a marginal, weight-dependent gain
   (ARPE-19), none on CHO."

**Figures:**

- `hek_dose_response.yaml` → `results/hek_dose_response.{pdf,svg}`. **The headline Arm B figure,
  a jeanplot job** (`jeanplot +.../hek_dose_response.yaml`). Per line (ARPE-19 | CHO), mean
  held-out pred-gRMSE vs the **number of HEK topology classes added** to the OTHER anchors:
  **x=0 = anchors only** (no HEK, Arm A, black diamond), x=1..5 = anchors + that many HEK classes
  (class count = presence of each of `{N+S, M, Lc, Lbl, Lbr}` in the combo). One jittered dot per
  combo + the median trend. The median descends monotonically over x=1..5 (ARPE-19 0.095→0.044,
  CHO 0.156→0.057); the per-combo scatter shows the honest spread (a single ill-chosen HEK class,
  e.g. CHO at 1 class, can exceed the anchors-only base, but 2+ classes robustly beat it). The
  panel is `biocomptools.jeanplot_panels.DoseResponsePanel` (reads `grmse_summary.csv`,
  `value_col=mean_heldout`); the job composes one per line into a `!Figure` row. **Tuning** (all
  `--flag value`): `--panel-w` / `--panel-h` (axes inches per panel, default 3.6 / 3.8),
  `--ylim-low` / `--ylim-high` (gRMSE axis), `--dpi`, `-o` / `--output-dir`, `++output_stem=`.
  Per-panel look (colors, `point_size`, `point_alpha`, `line_width`, `show_base`, `legend`) are
  `DoseResponsePanel` fields, editable in the YAML or cascade-fillable (`DoseResponsePanel[line=cho]: {…}`).
- `model_vs_repro_figure.py` → `results/model_vs_repro.{png,pdf}` (the time-matched
  model-error-vs-reproducibility scatter; spec in `model_vs_repro_plan.md`). Across-line points
  straddle the parity diagonal (model error ≈ between-line spread); within-line 10-day points sit
  above it (model ≈ 2× the tightest within-line floor — it is a smoothed approximation). The
  time-gap companion (model band over the reproducibility-vs-gap trend, à la fig5 F5) makes the
  "as accurate as a repeat ~1–3 months apart" statement explicit.
