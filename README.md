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
├── common/           shared Dracon vocabulary for Broodmon launchers
└── README.md
```

## Prerequisites

1. `biocomp`, `biocomptools`, `dracon`, and `jeanplot` installed (`uv pip install -e ...`).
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

## CLIs

- `jeanplot +plot/...` for everything under `plot/`. These jobs are Figure-typed
  YAML; biocomp-domain panels (CircuitPanel, NetworkDiagramPanel, MVPNetworkPanel,
  the per-network row composer, etc.) come from `biocomptools.jeanplot_panels`
  via `!import`. paper-jobs' shared vocab in `common/` wires biocomp data
  loading (model + dataset + prediction) into the same composition.
- `biocomp-plot +evaluate/...` for everything under `evaluate/`. These are
  still on the legacy biocomp-plot path.
- `biocomp-design +design/...`, `biocomp-train +train/...` — unchanged.

## Models

The paper's prediction models are the 63 outputs of the generalization
training sweep (`train/generalization/`), one per non-empty subset of
`{S, M, Lc, Lbl, Lbr, N}`. They ship with the repo at:

```
paper-jobs/models/generalization/<COND>.bestmodel.pickle
```

Letter codes:

- `S`   = single ERN
- `M`   = multi-ERN, 1 layer
- `Lc`  = multi-layer cascade
- `Lbl` = multi-layer bandpass (TRBL)
- `Lbr` = multi-layer bandpass (TLBR)
- `N`   = no sequestron

A subset code names the exact training scope, e.g. `SMLcLblLbrN` =
"trained on all six classes". Each model is regression-only (MSE,
`regression-layerinfo` config).

Fig 4 / Fig 5 presets in `plot/defaults/paper_*.yaml` resolve to specific
conditions via the `!PaperModel` template:

| Preset | Condition | Used for |
|--------|-----------|----------|
| `paper_ns.yaml`      | `SN`           | Fig 4.a, 4.b (dual / triple regions) |
| `paper_nsm.yaml`     | `SMN`          | Fig 4.e (cascade) |
| `paper_nsml.yaml`    | `SMLcLblLbrN`  | Fig 5 canonical (full topology coverage) |
| `paper_nsmlclbl.yaml`| `SMLcLblN`     | Fig 4.f.1 (right-bandpass generalization) |
| `paper_nsmlclbr.yaml`| `SMLcLbrN`     | Fig 4.f.2 (left-bandpass generalization) |

`paper-jobs/models/` itself only ships the design model
(`designer.pickle`, signature `tubatre-duodendrill-towellect`) — see
`models/README.md`.

**Note on the M designer signature**: the published M design run
(`dishippinni-aboutthemanatorse`) records a different model signature
(`nondentalissa-blackeredisplan-consiblenessoriza`). This is the *same*
underlying model as the shipped `designer.pickle` (`tubatre-duodendrill-towellect`) —
the signature mismatch is an artifact of a model-hashing algorithm
change between runs, not a different training. `design/mit_m.yaml`
correctly uses the shipped designer.

## Reproducing the figures

### Fig 4 — forward prediction on specific topologies

Per-panel prediction plots. Pick the model preset matching the panel:

```bash
# Fig 4.a (dual regions) and 4.b (triple regions) — NS model
jeanplot +plot/dataset_prediction.yaml +plot/defaults/paper_ns.yaml \
  ++dataset_file=data/basic_sets/<dual_or_triple_set>.yaml

# Fig 4.e (cascade) — NSM model
jeanplot +plot/dataset_prediction.yaml +plot/defaults/paper_nsm.yaml \
  ++dataset_file=data/basic_sets/cascade.yaml

# Fig 4.f.1 (right bandpass generalization) — NSMLcLbl model
jeanplot +plot/dataset_prediction.yaml +plot/defaults/paper_nsmlclbl.yaml \
  ++dataset_file=data/basic_sets/<right_bandpass_set>.yaml

# Fig 4.f.2 (left bandpass generalization) — NSMLcLbr model
jeanplot +plot/dataset_prediction.yaml +plot/defaults/paper_nsmlclbr.yaml \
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

#### Fig 6 validation — measured vs. predicted

Each of the three selected designs was physically built and measured.
The measured datasets live in the biocomp DB; `data/selected_designs/`
contains dataset selectors verified to be recipe-equivalent to each
selected run. Two jobs render the measured-vs-predicted panels —
I and T get a 2D combined panel, M gets a 3×3 z-slice grid with the
scaffold's (mKO2, eBFP2, mMaroon1) axis convention enforced:

```bash
biocomp-plot +evaluate/selected_designs.yaml     # I and T
biocomp-plot +evaluate/selected_designs_m.yaml   # M (z-slice grid)
```

Outputs land in `design/selected_runs/validation_plots/<model_signature>/`
(see the README there for the layout and the
`data/selected_designs/README.md` for the DB-recipe mapping).

### Training from scratch

The 63 paper prediction models are produced by the generalization sweep
(`train/generalization/`). Full sweep:

```bash
broodmon +paper-jobs/train/generalization/run.yaml
```

Single condition (e.g. for debugging):

```bash
biocomp-train +paper-jobs/train/generalization/start.yaml \
  ++training_set_file=paper-jobs/train/generalization/conditions/SMLcLblLbrN.yaml \
  ++seed=1
```

See `train/generalization/README.md` for layout and outputs.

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
| `plot/dataset_plot.yaml` | Ground-truth only — one figure per network: `[schematic \| dim-aware data view]`. 3D rows render a cube view + 3×3 z-slice grid. |
| `plot/dataset_prediction.yaml` | Per-network: `[schematic \| ground truth \| prediction \| MVP scatter]`. 3D rows: cube + 3×3 grid for both GT and prediction columns. Optional global MVP figure (`--show-mvp-global`). |
| `plot/dataset_summary.yaml` | Single PDF, one row per network with the same dim-aware data view. |
| `plot/measured_vs_predicted.yaml` | Single across-dataset scatter |
| `plot/benchmark_summary.yaml` | Multi-network PDF summary |
| `plot/fluo_densities.yaml` | KDE violin plots |
| `plot/innernodes.yaml` | Inner-node activation plots |
| `plot/uorfmatrix.yaml` | Per-uORF response matrices |
| `plot/recipe_prediction.yaml` | Single-recipe uniform-vs-experimental |
| `plot/scaffold_circuitplot.yaml` | Circuit diagrams for every recipe |
| `plot/validation/quantile_coverage.yaml` | CRPS / coverage / KS (distribution models only — not paper-canonical) |

See `plot/README.md` for the architecture (atomic-task expansion, row
template, embedded-metadata story) and `plot/figures/README.md` for
figure templates + the 3D row knobs (`slice_grid`, `slice_zrange`,
`stack_n_slices`, ...).

## Provenance

| Source | paper-jobs destination |
|--------|------------------------|
| `$BIOCOMP_ROOT/Training/raw/generalization_v3b_classweight/.../<DATE>-<COND>-000/training/*.bestmodel.pickle` | `models/generalization/<COND>.bestmodel.pickle` (63 files, ~11 MB total, in-repo) |
| `$BIOCOMP_ROOT/Models/designers/tubatre-duodendrill-towellect/tubatre-duodendrill-towellect.pickle` | `models/designer.pickle` |
| `biocomp-jobs/design/{tbase,start,mit_{i,t,m}_manual}.yaml` | `design/{tbase,start,mit_{i,t,m}}.yaml` (rewired: relative paths, scaffold includes pointed directly at chosen architectures, model default → `models/designer.pickle`) |
| `biocomp-jobs/design/architectures/{common,I_allern,T_2_fully_unlocked,two_and_one_skip}.yaml` | `design/architectures/` (T_2_fully_unlocked rewrapped as `recipes:` list) |
| `biocomp-jobs/plot/**` | `plot/**` (minus `__archived/`, `examples/`) |
| `biocomp-jobs/train/generalization/{start_exclusive,scripts/run_v3b_classweight,scripts/train_if_needed.sh,conditions/block6_Lsplit_classweight,topology_classes}` | `train/generalization/{start,run,train_if_needed.sh,conditions,topology_classes}` (rewired: includes target paper-jobs/data/basic_sets) |
| `biocomp-jobs/train/training_configs/{base,regression-only,regression-layerinfo}.yaml` | `train/training_configs/` |
| `biocomp-jobs/train/sample_efficiency/**` | `train/sample_efficiency/**` |
| `biocomp-jobs/train/all_architectures/{basic,composite,validation}_sets/**` | `data/**` |
