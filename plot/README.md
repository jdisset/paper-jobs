# `paper-jobs/plot/` — composable plot library

Reusable plot jobs against any (dataset, model) pair. Figure-specific
panels live in `figures/figN/` and pull from these tiers.

```
plot/
├── primitives/      single-panel YAMLs (paper-default presets)
├── compose/         multi-panel composers (rows, headers, mvp, pred-vs-gt, ...)
├── entry/           multi-figure entry points (dataset_plot, benchmark_summary, ...)
├── defaults/        CLI-layerable preset bundles (paper_ns, paper_nsml, ...)
├── broodmon/        parallel batch launchers (cross-product sweeps)
├── validation/      validation-specific plots (quantile coverage, smooth voxel)
└── profile/         profiling configs (pyinstrument launchers)
```

## Composition pattern

A typical job:

1. Pulls the skeleton: `<<(<): !include file:$DIR/../../common/skeleton.yaml`
   (or just `vocab.yaml` + `pipelines.yaml` for non-figure jobs).
2. Loads data via `!paper_predict` / `!paper_data` / `!load_paper_dataset`.
3. Either builds an inline `!Figure` / `!PaperFigure`, or includes a
   composer from `compose/`, or uses a full entry point from `entry/`.

Panel tags (`!SmoothPanel2D`, `!CubeStackPanel`, `!CircuitPanel`,
`!MVPNetworkPanel`, ...) come in via `common/vocab.yaml`. Paper-default
panel aliases (`!PaperSurface2D`, `!PaperCube3D`, `!PaperCircuit`, ...)
come in via `common/panels.yaml`. Pipeline helpers
(`!paper_predict`, `!paper_data`, `!network_plot_data`,
`!load_paper_dataset`, `!matrix_predict`) are Python-side in
`biocomptools.jeanplot_panels.pipelines` and exposed by
`common/pipelines.yaml`.

## What each tier owns

- **primitives/** — one panel + paper defaults. Drop-in via `<<: !include`
  inside a `!Figure`'s `children`.
- **compose/** — multi-panel composers. Each builds a full `!Figure`
  given a small set of `!require`d inputs (`plot_data`, `predicted_data`,
  `mvp_data`, ...). Templates, not loaders.
- **entry/** — user-facing reusable jobs: `dataset_plot`,
  `dataset_prediction`, `benchmark_summary`, `recipe_prediction`,
  `innernodes`, `fluo_densities`, `scaffold_circuitplot`, ...
  Accept `--dataset-file`, `--model-path`.
- **defaults/** — preset bundles. Layer on top of an entry point:
  `+plot/entry/dataset_prediction.yaml +plot/defaults/paper_nsml.yaml`.
- **broodmon/** — parallel-launcher YAMLs that fan an entry point across
  a list of (model, dataset) tuples.

## Quickstart

```bash
# data-only render of one network
jeanplot +plot/entry/dataset_plot.yaml \
  -d data/basic_sets/1_Single_CasE_no_ratios.yaml \
  -o /tmp/data_only

# prediction render
jeanplot +plot/entry/dataset_prediction.yaml \
  -d data/basic_sets/11_L1_uORFs.yaml \
  --model-path=models/generalization/SMLcLblLbrN.bestmodel.pickle

# parallel sweep
broodmon +plot/broodmon/plot_all_basic_sets.yaml
```
