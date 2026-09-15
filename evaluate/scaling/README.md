# PgU prediction-performance scaling

Data room for the paper figure comparing **random PgU-matrix sample selection**
(k = 1, 2, 3, ..., 64 random cells) against **handpicked scenarios**
(`single`, `3corners`, `diagonal`, `bounding_box1`, ...).

All models are trained on the full L1 uORF baseline (`11_L1_uORFs`) plus a
chosen subset of the 9×9 PgU matrix, then evaluated on the **full 9×9 matrix**
(both trained and held-out cells).

## Layout

```
evaluate/scaling/
├── README.md                          this file
├── data/
│   ├── random_sample_efficiency/
│   │   ├── stats.parquet              360 runs × 81 networks, schema below
│   │   ├── grids.parquet              per-run KNN-smoothed prediction grids
│   │   ├── groundtruth.parquet        per-network ground-truth grids
│   │   ├── Pgu_matrix_groundtruth.pdf
│   │   └── extraction_log.json        provenance of the above (feb 2026 run on roy)
│   │   └── stats_regenerated.parquet eRMSE-capable re-extraction (see note below)
│   └── handpicked/
│       ├── stats.parquet              9 scenarios × 81 networks (eRMSE columns incl.)
│       └── stats_log.json             provenance of the handpicked eval
├── models/
│   ├── random/            <run-id>/training/  (360 runs, k=1..64, ~30 reps/k)
│   └── handpicked/        {single,single_8x8,3corners,4corners,
│                           inner_4corners,inner_box1,bounding_box1,
│                           diagonal,full_matrix}/training/
├── scripts/
│   ├── pgu_subset_generator.py        SSOT for random + named subsets
│   ├── vocabulary.yaml                local Dracon vocabulary for launchers
│   ├── matrix_eval_logger.py          legacy in-training logger (restored)
│   ├── extract_stats.py               regenerate stats.parquet from any runs dir
│   ├── evaluate_handpicked.py         thin wrapper: handpicked → data/handpicked/stats.parquet
│   ├── plot_scaling.py                the figure (random band + handpicked stars)
│   ├── scaling_plot.yaml              RMSE/grid_rmse/... preset (with noise-floor line)
│   ├── scaling_plot_ermse.yaml        eRMSE preset — excess RMSE (see below)
│   ├── scaling_plot_grmse.yaml        gRMSE preset — the Fig 3d metric (layers over the eRMSE preset)
│   ├── sample_efficiency_pgu.broodmon.yaml   random-subset training sweep
│   ├── named_matrix_scenarios.broodmon.yaml  handpicked-scenario training sweep
│   ├── legacy_03_plot_gridrmse_per_matrix_model.py   (per-matrix DB barplot)
│   └── legacy_fig2C_pgu_comparison.py                (hardcoded-values barplot)
└── figures/                           rendered output (pdf + png)
```

## Schema — `stats.parquet`

One row per `(run_name, network)` pair. Key columns:

| column | meaning |
|---|---|
| `run_name` | training-run dir name (random) or scenario label (handpicked) |
| `model_signature` | `BiocompModel.signature` at load time |
| `k` | number of matrix cells in training subset |
| `ern_uorf`, `target_uorf` | uORF strength pair for this matrix cell (0 / 5 / 10 / 20 / 30 / 40 / 50 / 60 / 80) |
| `was_trained` | True iff this cell was in the training subset |
| `rmse` | per-datapoint RMSE (latent units) on this network's data |
| `grid_rmse` | RMSE on the KNN-smoothed prediction grid vs ground-truth grid |
| `grid_nrmse` | `grid_rmse / local_std` — noise-normalized |
| `grid_snr`, `grid_kl`, `grid_r_squared`, `grid_gt_var` | other `enable_gridstats=True` outputs |
| `model_rmse_latent` | mRMSE: model vs data on the density-balanced subsample |
| `kernel_rmse_latent` | kRMSE: data vs its own KNN kernel-regression = the noise floor |
| `ermse_latent` | per-cell eRMSE = `sqrt(max(0, mMSE − kMSE))` (`biocomp.metric_utils.ermse`) |
| `data_nrmse`, `noise_relative_error` | NRE-style metrics |
| `latent_{mean,std,min,max}` | summary of predicted values |

The `model/kernel/ermse_latent` columns were added after the original Feb-2026
extraction. `extract_stats.py` now persists them; the frozen
`random_sample_efficiency/stats.parquet` predates them, so the eRMSE plot reads
`stats_regenerated.parquet` (a full 360-run re-extraction). Promote
`stats_regenerated.parquet` → `stats.parquet` to make it canonical once verified.

## gRMSE — the Fig 3d metric

`gRMSE = grid_rmse` is the RMSE of the KNN-smoothed prediction grid vs the
ground-truth grid, meaned over a run's 81 matrix cells — the **same metric as
the panel a/b matrix pill**. It is a clean diminishing-returns learning curve
(0.10 at k=1 → 0.015 at k=64). Unlike eRMSE it is **not** noise-corrected (the
kernel floor is not subtracted), and the plotter draws no noise-floor line for
it (undefined on the smoothed grid); `baselines.json` still carries a k=81
`perfect_overfit_grid_rmse` (0.135) you can overlay via `show_perfect_overfit`.

```bash
cd evaluate/scaling/scripts
uv run --no-project python plot_scaling.py +scaling_plot_grmse.yaml
# writes figures/fig3/out/scaling_grmse.{pdf,svg,png}  (the Fig 3 panel-d output dir)
```

`scaling_plot_grmse.yaml` is a thin layer over `scaling_plot_ermse.yaml`:
identical styling / data sources / random+handpicked treatment, overriding only
`metric: grid_rmse`, the y-label, and the output basename.

## Excess RMSE (eRMSE) — the alternative noise-corrected metric

`eRMSE = sqrt(mRMSE² − kRMSE²)` is the model's error **above the irreducible
noise floor** (kRMSE = how well a KNN kernel regression predicts the data from
itself). Subtracting the floor also turns the flat raw-RMSE curve into a clean
diminishing-returns learning curve. Aggregation follows the
`biocomp.metric_utils.ermse` contract: pool model/kernel in MSE space across a
run's 81 matrix cells, then take the root once.

```bash
cd evaluate/scaling/scripts
uv run --no-project python plot_scaling.py +scaling_plot_ermse.yaml
# writes figures/fig3/out/scaling_ermse.{pdf,svg,png}  (formats configurable via save_formats)
```

Each handpicked cross is named via a dashed-grey **leader** to a label row along
the top (`handpicked_show_labels: true`; tune `handpicked_label_y`,
`handpicked_label_min_gap`, `handpicked_label_fontsize`, `handpicked_leader_*`).
The std/error bars use `random_error_alpha` (lighter than the mean line).

Blue = random subsets (mean line + shaded **±1 std** band by default), orange ×
= handpicked scenarios; x-axis is the number of ERN-pair cells trained on.

The random spread mode is `random_error_mode`: `std` (default), `percentile`
(distribution-free band between `random_percentiles`, default 10–90), `ci`
(narrow CI on the mean, `mean ± random_ci_z·SE`), `minmax`, or `none`. Min/max
is deliberately not the default — it widens with the number of draws and is not
an achievable floor, which is what made well-placed handpicked subsets look like
they "beat the minimum". std/percentile show the actual draw-to-draw variance.

Override fields with the **dash** form (`--random-error-mode percentile`,
`--unseen-only true`, `--out-dir /tmp/x`); `++name=` only sets context vars, not
Pydantic fields.

> **DB dependency:** rebuilding the PgU matrix requires the `input_axes`
> recipe fix (legacy `x1`/`x2` axis-mapping migration). If a fresh
> re-extraction fails on `2023-11-26_MatrixPgu_(Pgu)+(PguR_Y+B)` with an
> "input_axes name 'x1'…" error, the DB recipes need the
> `biocomp-devbook/claude/fix_legacy_input_axes_db.py` patch (or a
> `biocomp-updatedb` with current `biocomp/recipe.py`).

## Reproducing the numbers

### 0. Re-run the training sweeps

The Broodmon launchers are Dracon-composed from the shared
`common/broodmon.yaml` vocabulary and emit typed `!Job` specs:

```bash
broodmon +evaluate/scaling/scripts/sample_efficiency_pgu.broodmon.yaml
broodmon +evaluate/scaling/scripts/named_matrix_scenarios.broodmon.yaml
```

Override sweep knobs directly, for example:

```bash
broodmon +evaluate/scaling/scripts/sample_efficiency_pgu.broodmon.yaml \
  ++sample_counts="[1,2]" ++n_replicates=2
```

### 1. Re-aggregate the random sweep from the on-disk models

```bash
cd scripts
uv run --no-project python extract_stats.py \
  --runs-dir ../models/random \
  --out ../data/random_sample_efficiency/stats_regenerated.parquet
```

Then compare against `stats.parquet` (which was produced on roy in Feb 2026).
Expect bit-equivalence up to DB drift — the `stats.parquet` here is the
frozen version used for the figure.

### 2. Evaluate the handpicked models from scratch

```bash
cd scripts
uv run --no-project python evaluate_handpicked.py
```

Writes `../data/handpicked/stats.parquet` with 9 × 81 = 729 rows. Re-run
if the underlying `BiocompModel.load()` pipeline changes.

### 3. Plot

```bash
cd scripts
uv run --no-project python plot_scaling.py +scaling_plot_grmse.yaml   # Fig 3d (gRMSE)
uv run --no-project python plot_scaling.py +scaling_plot_ermse.yaml   # eRMSE alternative
uv run --no-project python plot_scaling.py                       # rmse, full matrix (no preset)
uv run --no-project python plot_scaling.py --unseen-only         # rmse, held-out only
uv run --no-project python plot_scaling.py --metric grid_rmse    # grid metric, default styling
```

Output lands in `../figures/scaling_<metric>[_unseen].{pdf,png}`.

## Provenance and caveats

- **Random sweep (`sample_efficiency_pgu_v1`)**: 360 successful runs from the
  Feb 2026 broodmon pass on `roy`, k ∈ {1, 2, 3, 4, 5, 8, 12, 16, 24, 32, 48, 64},
  ~30 replicates per k. Seed per (k, replicate_id): `k * 1000 + replicate_id`
  (see `pgu_subset_generator.py::PguSubsetGenerator.generate_subset`). Each
  run used `MatrixEvalLogger` (later replaced by YAML PlotJob
  `plot/figures/pred_matrix_deferred.yaml`). The eval calls
  `NetworkPrediction(input_order=[[1, 0]], enable_gridstats=True)` on the full
  `2023-11-26_MatrixPgu` dataset.

- **Handpicked runs (`named_matrix_pgu_11_L1_uORFs_2d_*`)**: Mar 3 2026,
  **one replicate per scenario** (replicate_id=0). These runs were started
  *after* the logger refactor and did not persist `matrix_eval/` dirs, so
  we regenerate their stats via `evaluate_handpicked.py`. The bestmodel
  pickles are preserved under `models/handpicked/<scenario>/training/`.

- **Not the same cohort as the older `01-matrices/*All`/`*Pgu` DB models.**
  Those models (queried by `legacy_03_plot_gridrmse_per_matrix_model.py`)
  only have plain per-datapoint `RMSE` in the current SQLite DB — no
  `grid_rmse` / `grid_nrmse`. The `fig2C_pgu_comparison.py` hardcoded
  Pgu values (minimal=0.034, threeCorners=0.021, …) could not be matched
  against the current DB; they may come from a prior DB snapshot.

- **Deterministic?** Training is re-seeded per run but the matrix subset
  is deterministic given `(k, replicate_id)`. Re-training from the same
  subset will not reproduce the bestmodel pickle bit-for-bit (GPU non-
  determinism), but should produce very similar metrics.

## Results snapshot (Apr 2026 re-evaluation)

### Random sweep — mean per-datapoint RMSE over full 9×9 matrix, aggregated per k

| k | RMSE mean ± std | RMSE min–max | grid_nRMSE mean ± std | n |
|---|---|---|---|---|
| 1 | 0.063 ± 0.017 | 0.054–0.118 | 2.85 ± 2.37 | 30 |
| 2 | 0.056 ± 0.007 | 0.052–0.081 | 2.10 ± 1.10 | 30 |
| 3 | 0.053 ± 0.002 | 0.051–0.062 | 1.63 ± 0.37 | 30 |
| 4 | 0.053 ± 0.001 | 0.052–0.056 | 1.69 ± 0.16 | 30 |
| 5 | 0.055 ± 0.001 | 0.053–0.057 | 1.91 ± 0.23 | 30 |
| 8 | 0.056 ± 0.001 | 0.054–0.057 | 2.15 ± 0.08 | 30 |
| 12 | 0.056 ± 0.001 | 0.055–0.057 | 2.18 ± 0.07 | 30 |
| 16 | 0.056 ± 0.001 | 0.054–0.057 | 2.22 ± 0.06 | 30 |
| 24 | 0.056 ± 0.000 | 0.055–0.056 | 2.24 ± 0.04 | 30 |
| 32 | 0.056 ± 0.000 | 0.055–0.056 | 2.26 ± 0.03 | 30 |
| 48 | 0.056 ± 0.000 | 0.056–0.056 | 2.33 ± 0.03 | 30 |
| 64 | 0.056 ± 0.000 | 0.055–0.056 | 2.33 ± 0.02 | 30 |

### Handpicked scenarios — mean per-datapoint RMSE over full 9×9 matrix

| scenario | k | RMSE (full) | RMSE (unseen only) | grid_nRMSE (full) |
|---|---|---|---|---|
| `single` ([0,0]) | 1 | **0.068** | 0.068 | 3.76 |
| `single_8x8` ([80,80]) | 1 | **0.115** | 0.116 | 2.76 |
| `3corners` | 3 | **0.060** | 0.058 | 2.77 |
| `4corners` | 4 | 0.060 | 0.059 | 2.48 |
| `inner_4corners` | 4 | 0.057 | 0.058 | 2.18 |
| `inner_box1` | 8 | 0.059 | 0.061 | 2.22 |
| `diagonal` | 9 | 0.056 | 0.056 | 2.26 |
| `bounding_box1` | 32 | 0.056 | 0.050 | 2.28 |
| `full_matrix` | 81 | 0.056 | — | 2.27 |

### Key observation

The handpicked scenarios **do not clearly beat random selection** at matched k
in this cohort (single replicate per scenario, Mar 2026 runs). `single_8x8`
(one training point in the top-right) is the worst case: its RMSE (0.115)
falls at the upper edge of the k=1 random min–max band. Other handpicked
scenarios land near the random mean. This differs from the `fig2C`
hardcoded values (threeCorners Pgu=0.021, etc.), which came from a prior
cohort not reproducible against the current DB.

## Known quirks

- `grid_nrmse` on this dataset is non-monotonic in k (drops from ~2.9 at k=1
  to ~1.6 at k=3, rises back toward ~2.3 by k=64). Plain per-datapoint `rmse`
  is flatter across k but its *variance* shrinks monotonically with k — that
  is the sample-efficiency signature. The paper figure uses `rmse`.

- The `k=81` handpicked scenario (`full_matrix`) trains on the same networks
  it is evaluated on, so its `was_trained=True` is 81/81 — it is a
  training-loss lower-bound, not a generalization number.
