# paper-jobs

Reproducible Dracon jobs for the **"Biomorphic Neural Networks for
Neuromorphic Synthetic Biology"** manuscript (Disset et al., 2026).
Each figure in the paper maps to a job — or small group of jobs — in
this repo.

This is a data + configuration repo, not a Python package. It depends
on three locally-installed projects:

- [`biocomp`](https://github.com/...) — the core ML framework (JAX-based BNNs)
- [`biocomptools`](https://github.com/...) — training / plotting / design CLIs
- [`dracon`](https://github.com/...) — YAML composition engine

## Layout

```
paper-jobs/
├── models/           canonical trained model pickles
├── data/             dataset YAMLs (DB-backed NetworkSet queries)
├── train/            training entry points (regression-only + sample efficiency)
├── evaluate/         quantitative benchmarks (Fig 5 summary numbers)
├── design/           Fig 6 design jobs + published run artifacts
├── plot/             all plot entry points + reusable figure templates
└── README.md
```

## Prerequisites

1. `biocomp`, `biocomptools`, and `dracon` installed (`uv pip install -e ...`).
2. The project-wide SQLite database (`$BIOCOMP_SQLITE_DB_PATH`) populated
   with experiments referenced by `data/basic_sets/*.yaml`. Obtain from
   the project maintainer — the raw experimental data is not distributed
   in this repo.
3. Environment variables (in `~/.zshrc` or `.envrc`):
   ```bash
   export BIOCOMP_ROOT=/path/to/scratch/output/dir
   export BIOCOMP_SQLITE_DB_PATH=$BIOCOMP_ROOT/biocompdb.sqlite
   ```
   Plot jobs write under `$BIOCOMP_ROOT/Plots/...` by default; override
   with `++output_dir=...`.

## Models

| File | Used for | Provenance |
|------|----------|------------|
| `models/forward_nsml.bestmodel.pickle` | Fig 5 canonical forward | `sledonei-overection-hishericabi` (SMLN_1), lowest mean grid_nRMSE (1.645) on `validated_designs` among regression-only SMLN models |
| `models/forward_ns.bestmodel.pickle`   | Fig 4.a, Fig 4.b | `andancelerot-nontologicallyop-electionma` (SN_1) |
| `models/forward_nsm.bestmodel.pickle`  | Fig 4.e | `horousedthesec-overactat-whitectlyana` (SMN_1) |
| `models/forward_nsmlclbl.bestmodel.pickle` | Fig 4.f.1 (right bandpass) | `werediscussionali-…` (v3b_classweight SMLcLblN) |
| `models/forward_nsmlclbr.bestmodel.pickle` | Fig 4.f.2 (left bandpass)  | `betractednessma-…` (v3b_classweight SMLcLbrN) |
| `models/designer.pickle`               | Fig 6 designer (I, T) | `tubatre-duodendrill-towellect` |

All are regression-only (MSE loss) models trained on subsets of the
generalization condition classes. Letter codes:

- `S` = single_ern
- `M` = multi_ern_1layer
- `L` = multi_layer
- `N` = no_sequestron

i.e. `NSML` = "trained on S+M+L+N".

**Missing**: the original Fig 6 *M* design used a different designer
model (`nondentalissa-blackeredisplan-consiblenessoriza`) whose pickle
was not preserved. The `design/mit_m.yaml` job falls back to the
shipped `designer.pickle`; rerunning will produce a new design that
differs numerically from the published `dishippinni-aboutthemanatorse`.
The original result's YAML + summary PDF + rendered panels are
preserved under `design/selected_runs/mit_m/` for reference.

## Reproducing the figures

### Fig 4 — forward prediction on specific topologies

Per-panel prediction plots. Pick the model preset matching the panel:

```bash
# Fig 4.a (dual regions) and 4.b (triple regions) — NS model
biocomp-plot +plot/dataset_prediction.yaml +plot/defaults/paper_ns.yaml \
  ++dataset_file=data/basic_sets/<dual_or_triple_set>.yaml

# Fig 4.e (cascade) — NSM model
biocomp-plot +plot/dataset_prediction.yaml +plot/defaults/paper_nsm.yaml \
  ++dataset_file=data/basic_sets/cascade.yaml

# Fig 4.f.1 (right bandpass generalization) — NSMLcLbl model
biocomp-plot +plot/dataset_prediction.yaml +plot/defaults/paper_nsmlclbl.yaml \
  ++dataset_file=data/basic_sets/<right_bandpass_set>.yaml

# Fig 4.f.2 (left bandpass generalization) — NSMLcLbr model
biocomp-plot +plot/dataset_prediction.yaml +plot/defaults/paper_nsmlclbr.yaml \
  ++dataset_file=data/basic_sets/<left_bandpass_set>.yaml
```

### Fig 5 — canonical forward-model evaluation

Measured-vs-predicted scatter + benchmark summary across the full
paper training set, using the NSML model:

```bash
# MVP scatter
biocomp-plot +evaluate/measured_vs_predicted.yaml

# Benchmark sweep (all three forward models on validated_designs)
broodmon +evaluate/benchmark.yaml
```

### Fig 6 — circuit design

Three design jobs produce 2D fluorescence-output patterns for the
MIT "I", "T", and "M" logos:

```bash
biocomp-design +design/mit_i.yaml    # ~10-30 min on GPU
biocomp-design +design/mit_t.yaml
biocomp-design +design/mit_m.yaml
```

Hyperparameters match the configurations that produced the published
selected runs (`assedtheyweredtheha-xenophistodd` for I,
`aurationallyan-pentandisen` for T, `dishippinni-aboutthemanatorse`
for M). Re-runs are stochastic — expect comparable-quality designs,
not bit-exact reproductions.

Published selected-run artifacts (recipe YAML + summary PDF + rendered
circuit/network/prediction PNGs) are in `design/selected_runs/mit_{i,t,m}/`.

### Training from scratch

The shipped `forward_*.bestmodel.pickle` models were trained as part of
the larger `biocomp-jobs/train/generalization/` experiment. A minimal
per-condition training command (one epoch, one seed):

```bash
biocomp-train +train/start.yaml \
  ++base_config=regression-only \
  ++training_set_file=data/all_architectures/all_training_sets_v2.yaml \
  ++epochs=20
```

Sample-efficiency sweeps (supplementary):

```bash
broodmon +train/sample_efficiency/start.yaml
```

## Supplementary plots

All plot entry points in `plot/` work with any of the paper-jobs
models by layering the matching `plot/defaults/paper_*.yaml` preset.
Entry points:

| File | Purpose |
|------|---------|
| `plot/dataset_plot.yaml` | Ground-truth only |
| `plot/dataset_prediction.yaml` | GT + prediction side by side |
| `plot/measured_vs_predicted.yaml` | Single scatter |
| `plot/benchmark_summary.yaml` | Multi-network PDF summary |
| `plot/fluo_densities.yaml` | KDE violin plots |
| `plot/innernodes.yaml` | Inner-node activation plots |
| `plot/uorfmatrix.yaml` | Per-uORF response matrices |
| `plot/recipe_prediction.yaml` | Single-recipe uniform grid |
| `plot/scaffold_circuitplot.yaml` | Circuit diagrams for every recipe |
| `plot/validation/quantile_coverage.yaml` | CRPS / coverage / KS (distribution models only — not paper-canonical) |

## Open questions

1. **M designer model** (`nondentalissa-blackeredisplan-consiblenessoriza`):
   pickle is not on any reachable filesystem (checked local dropbox and roy).
   The `design/mit_m.yaml` job falls back to the generic `designer.pickle`;
   rerunning will produce a new M design that differs numerically from
   `dishippinni-aboutthemanatorse`. The published M run's artifacts are
   preserved under `design/selected_runs/mit_m/`.
2. **Improved NSML candidate** (`mysentist-milliferoupi-servandri`, mean
   grid_nRMSE 1.575 vs shipped `sledonei` at 1.645): eval stats.json
   exists on roy under `…/generalization_v3/eval_all/mysentist-…/stats.json`
   but the best-model pickle was not retained.

## Provenance

| Source path | paper-jobs destination |
|------------|------------------------|
| `biocomp-jobs/analysis/generalization/models/SMLN_1/sledonei-overection-hishericabi.bestmodel.pickle` | `models/forward_nsml.bestmodel.pickle` |
| `biocomp-jobs/analysis/generalization/models/SN_1/andancelerot-nontologicallyop-electionma.bestmodel.pickle` | `models/forward_ns.bestmodel.pickle` |
| `biocomp-jobs/analysis/generalization/models/SMN_1/horousedthesec-overactat-whitectlyana.bestmodel.pickle` | `models/forward_nsm.bestmodel.pickle` |
| `$BIOCOMP_ROOT/Models/designers/tubatre-duodendrill-towellect/tubatre-duodendrill-towellect.pickle` | `models/designer.pickle` |
| `biocomp-jobs/design/{tbase,start,mit_{i,t,m}_manual}.yaml` | `design/{tbase,start,mit_{i,t,m}}.yaml` (rewired: relative paths, scaffold includes pointed directly at chosen architectures, model default → `models/designer.pickle`) |
| `biocomp-jobs/design/architectures/{common,I_allern,T_2_fully_unlocked,two_and_one_skip}.yaml` | `design/architectures/` (T_2_fully_unlocked rewrapped as `recipes:` list) |
| `biocomp-jobs/plot/**` | `plot/**` (minus `__archived/`, `examples/`) |
| `biocomp-jobs/train/start.yaml` + `training_configs/{base,regression-only}.yaml` | `train/` |
| `biocomp-jobs/train/sample_efficiency/**` | `train/sample_efficiency/**` |
| `biocomp-jobs/train/all_architectures/{basic,composite,validation}_sets/**` | `data/**` |
