# `paper-jobs/plot/` — composable plot library

Reusable plot jobs against any (dataset, model) pair. Figure-specific
panels live in `figures/figN/` and pull from these tiers.

Roles (see `refactors/plot_layer_v2/SPEC.md`): a **template** is a `!fn`
constructor (`!PaperSurface2D`, `!PaperUORFMatrix`, layerable via `__extras__`);
a **fragment** is an includable mapping merged via `<<{+<}:`; a **job** is a
runnable file.

```
plot/
├── templates/       multi-panel templates (rows, headers, mvp, pred-vs-gt, ...)
├── jobs/            runnable jobs (dataset, dataset_prediction, benchmark_summary, ...)
├── fragments/       CLI-layerable fragment bundles (paper_ns, paper_nsml, ...)
├── broodmon/        parallel batch launchers (cross-product sweeps)
├── validation/      validation-specific plots (quantile coverage, smooth voxel)
└── profile/         profiling configs (pyinstrument launchers)
```

Single-panel paper presets (`!PaperSurface2D`, `!PaperCube3D`,
`!PaperUORFMatrix`, ...) are `!fn` templates in `common/panels.yaml` — drop one
into a `!Figure`'s `children` and override per-instance via extra kwargs (they
flow through `__extras__`). (The former `plot/primitives/` single-panel YAMLs
were folded into these templates.)

## Composition pattern

A typical job:

1. Pulls the skeleton: `<<(<): !include file:$DIR/../../common/skeleton.yaml`
   (or just `vocab.yaml` + `pipelines.yaml` for non-figure jobs).
2. Loads data via `!paper_predict` / `!paper_data` / `!load_paper_dataset`.
3. Either builds an inline `!Figure` / `!PaperFigure`, or includes a
   composer from `templates/`, or uses a full entry point from `jobs/`.

Panel tags (`!SmoothPanel2D`, `!CubeStackPanel`, `!CircuitPanel`,
`!MVPNetworkPanel`, ...) come in via `common/vocab.yaml`. Paper-default
panel aliases (`!PaperSurface2D`, `!PaperCube3D`, `!PaperCircuit`, ...)
come in via `common/panels.yaml`. Pipeline helpers
(`!paper_predict`, `!paper_data`, `!network_plot_data`,
`!load_paper_dataset`, `!matrix_predict`) are Python-side in
`biocomptools.jeanplot_panels.pipelines` and exposed by
`common/pipelines.yaml`.

## What each tier owns

- **templates/** — multi-panel templates. Each builds a full `!Figure` or row
  `!Container` given a small set of `!require`d inputs (`plot_data`,
  `predicted_data`, `mvp_data`, `item`+`bench`, ...). Templates, not loaders.
- **jobs/** — user-facing reusable jobs: `dataset`,
  `dataset_prediction`, `benchmark_summary`, `recipe_prediction`,
  `fluo_densities`, `scaffold_circuitplot`, ...
  Accept `--dataset-file`, `--model-path`.
- **fragments/** — preset bundles. Layer on top of an entry point:
  `+plot/jobs/dataset_prediction.yaml +plot/fragments/paper_nsml.yaml`.
- **broodmon/** — parallel-launcher YAMLs that fan an entry point across
  a list of (model, dataset) tuples.

## Quickstart

```bash
# data-only render of one network
jeanplot +plot/jobs/dataset_plot.yaml \
  -d data/basic_sets/1_Single_CasE_no_ratios.yaml \
  -o /tmp/data_only

# prediction render
jeanplot +plot/jobs/dataset_prediction.yaml \
  -d data/basic_sets/11_L1_uORFs.yaml \
  --model-path=models/generalization/SMLcLblLbrN.bestmodel.pickle

# parallel sweep
broodmon +plot/broodmon/plot_all_basic_sets.yaml
```
