# paper-jobs

Reproducible Dracon jobs for the **"Biomorphic Neural Networks for
Neuromorphic Synthetic Biology"** manuscript (Disset et al., 2026).
Each manuscript figure maps to a directory under `figures/`.

This is a data + configuration repo, not a Python package. It depends
on locally-installed companion projects:

- [`biocomp`](https://github.com/...) — core ML framework (JAX-based BNNs)
- [`biocomptools`](https://github.com/...) — training / plotting / design CLIs
- [`jeanplot`](https://github.com/...) — figure-composition runtime
- [`dracon`](https://github.com/...) — YAML composition engine

## Layout

```
paper-jobs/
├── figures/             ← per-figure entry points (the front door)
│   ├── fig1/            Fig 1 — building blocks
│   ├── fig3/            Fig 3 — uORF tuning matrix
│   ├── fig4/            Fig 4 — compositional circuits
│   ├── fig5/            Fig 5 — modules + generalization
│   └── fig6/            Fig 6 — generative design
├── plot/                ← composable plot library
│   ├── primitives/      single-panel YAMLs
│   ├── compose/         multi-panel composers
│   ├── entry/           multi-figure entry points
│   ├── defaults/        preset bundles
│   ├── broodmon/        parallel launchers
│   ├── validation/      validation plots
│   └── profile/         profiling configs
├── common/              ← paper-wide vocab (!fn templates, panel imports, theme)
├── data/                ← dataset YAMLs (DB-backed NetworkSet queries)
├── models/              ← canonical trained model pickles
├── train/               ← training entry points
├── design/              ← scaffolds, targets, design configs, archived selected runs
├── evaluate/            ← non-fig-mapped quantitative jobs (scaling study, ...)
├── special_study/       ← scratch / one-off scripts (kept locally, not tracked)
└── archive/             ← companion-site builder (browsable static archive)
```

## Reproducing a figure

```bash
# Fig 4 dual-region prediction
jeanplot +figures/fig4/dualRegion.yaml \
  ++model_path=models/generalization/SN.bestmodel.pickle

# Same panel, experimental data only
jeanplot +figures/fig4/dualRegion.yaml ++mode=data

# Fig 6 design + validation
biocomp-design +figures/fig6/design_mit_i.yaml
biocomp-plot   +figures/fig6/validate_it.yaml

# Fig 5 benchmark sweep
broodmon       +figures/fig5/benchmark.yaml
```

Each `figures/fig{N}/README.md` lists every entry point and its
manuscript subpanel role.

## Prerequisites

1. `biocomp`, `biocomptools`, `dracon`, `jeanplot` installed (`uv pip install -e ...`).
2. The project-wide SQLite database (`$BIOCOMP_SQLITE_DB_PATH`)
   populated with experiments referenced by `data/basic_sets/*.yaml`.
3. Environment:
   ```bash
   export BIOCOMP_ROOT=/path/to/scratch/output/dir
   export BIOCOMP_SQLITE_DB_PATH=$BIOCOMP_ROOT/biocompdb.sqlite
   ```
   Plot jobs default-write under `$BIOCOMP_ROOT/Plots/...`; override
   with `++output_dir=...`.

## Composing your own plot

The `plot/` library is three-tiered — see `plot/README.md`. The typical
recipe:

```yaml
<<(<): !include file:$DIR/../../common/plot_vocab.yaml
<<(<): !include file:$DIR/../../common/paper_pipelines.yaml

!define D: !paper_predict      # or !paper_data for ground truth
  xp_name:    <experiment>
  rcp_name:   <recipe>
  model_path: ${model_path}
  mode:       ${mode}          # prediction | data

figure: !Figure
  output_dir:  ${output_dir}
  output_file: ${output_file}
  children:
    - !SmoothPanel2D
      plot_data: ${network_plot_data([D], rescaler=_rescaler)}
      vlims: ${vlims}
      # ...
```

Panel types (`!SmoothPanel2D`, `!CubeStackPanel`, `!CircuitPanel`,
`!MVPNetworkPanel`, ...) are imported into the YAML namespace by
`common/jeanplot_panels.yaml`. Data loaders (`!paper_data`,
`!paper_predict`, `!network_plot_data`, `!load_paper_dataset`) are
registered Python-side in `biocomptools.jeanplot_panels.pipelines` and
exposed through `common/paper_pipelines.yaml`.

## Training from scratch

The 63 generalization models in `models/generalization/` come from the
sweep in `train/generalization/`:

```bash
broodmon +train/generalization/run.yaml
biocomp-train +train/generalization/start.yaml \
  ++training_set_file=train/generalization/conditions/SMLcLblLbrN.yaml \
  ++seed=1
```

See `train/generalization/README.md` for layout and outputs.

## Provenance

| Source | paper-jobs destination |
|--------|------------------------|
| `$BIOCOMP_ROOT/Training/raw/generalization_v3b_classweight/.../<DATE>-<COND>-000/training/*.bestmodel.pickle` | `models/generalization/<COND>.bestmodel.pickle` |
| `$BIOCOMP_ROOT/Models/designers/tubatre-duodendrill-towellect/tubatre-duodendrill-towellect.pickle` | `models/designer.pickle` |
| `biocomp-jobs/design/{tbase,start,mit_{i,t,m}_manual}.yaml` | `figures/fig6/{tbase,start,design_mit_{i,t,m}}.yaml` |
| `biocomp-jobs/design/architectures/{common,I_allern,T_2_fully_unlocked,two_and_one_skip}.yaml` | `design/architectures/` |
| `biocomp-jobs/plot/**` | `plot/{primitives,compose,entry}/**` |
| `biocomp-jobs/train/generalization/...` | `train/generalization/` |
| `biocomp-jobs/train/all_architectures/{basic,composite,validation}_sets/**` | `data/{basic,composite,validation}_sets/**` |
