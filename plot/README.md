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
├── replicates/      replicate-divergence ground-truth surfaces (per group)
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
`!load_paper_dataset`, `!load_recipe_dataset`, `!load_figure_dataset`,
`!matrix_predict`) are Python-side in
`biocomptools.jeanplot_panels.pipelines` and exposed by
`common/pipelines.yaml`.

## What each tier owns

- **templates/** — multi-panel templates. Each builds a full `!Figure` or row
  `!Container` given a small set of `!require`d inputs (`plot_data`,
  `predicted_data`, `mvp_data`, `item`+`bench`, ...). Templates, not loaders.
- **jobs/** — user-facing reusable jobs: `dataset`, `dataset_table`,
  `dataset_prediction`, `dataset_plot`, `circuit_data`, `benchmark_summary`,
  `recipe_prediction`, `fluo_densities`, `scaffold_circuitplot`, ...
  Accept `--dataset-file` / `--model-path`, or address one circuit by
  `++experiment/++recipe` (latest calibration).
  - `dataset` renders **one** per-network row; `dataset_table` composes **one row per
    network** of a NetworkSet into a single aligned `!PaperTopologyTable` — a header row
    + booktabs rules + one row per circuit, every column pinned to a shared width so rows
    line up. Columns: **Network · Genetic circuit · Prediction · Experimental data**
    (Prediction before Experimental). Each data cell is a fixed-2:1 **`!PaperDataBlock`**
    (two sub-views by dim — SSOT for prediction AND experimental); the Experimental cell
    holds ALL replicates side by side. `--mode=table` (the table job's default) turns on
    the metric pills — **model gRMSE** (prediction, RMS-pooled over replicates) + a
    cell-type chip; **rep gRMSE** (top-middle) + **noise** (bottom-right) + per-replicate
    gRMSE + chip on the Experimental cell. Both jobs share the row body
    `templates/dataset_row.yaml`. Header text + widths are SSOT in `common/plot_modes.yaml`;
    all visual defaults are the `theme.yaml` cascade. See `common/README.md` → **Data
    block** + **Metric badges** + **Topology table**.
  - `design_summary` is the one **programmatic-only** job: it `!require result:`
    (a `DesignResult`) and is composed by `biocomptools.run_design` with that
    object injected into context (per kept design) — not runnable via the bare
    `jeanplot` CLI. `summary_plot_job` in `figures/fig6/start.yaml` points design
    runs at it; it composes `!PaperSurface2D` / `!LatticeHeatmapPanel` /
    `!PaperCircuit` / `!PaperNetworkDiagram` on an identity rescaler (design data
    is already latent).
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

# one circuit by (experiment, recipe) — latest calibration, no dataset YAML
# (circuit_data also stacks the per-channel fluorescence strip under the row)
jeanplot +plot/jobs/circuit_data.yaml ++experiment=2025-08-21_MIT1 ++recipe=DOTv1_1

# prediction render
jeanplot +plot/jobs/dataset_prediction.yaml \
  -d data/basic_sets/11_L1_uORFs.yaml \
  --model-path=models/generalization/SMLcLblLbrN.bestmodel.pickle

# per-topology TABLE — one row per network, metric pills + replicate strips
jeanplot +plot/jobs/dataset_table.yaml \
  -d data/basic_sets/4_Dual_Region_TLBR_no_uORFS_ratios.yaml \
  --model-path=models/generalization/SN.bestmodel.pickle

# single row with the table columns (badges) for one circuit
jeanplot +plot/jobs/dataset.yaml ++experiment=2023-10-31_ConstraintsV2_4 ++recipe=DRv2_T2 \
  --model-path=models/generalization/SN.bestmodel.pickle ++mode=table

# parallel sweep
broodmon +plot/broodmon/plot_all_basic_sets.yaml
```
