# `paper-jobs/plot/` — composable plot library

The plotting layer is split into three tiers. Reproducibility-driven
*figures* (see `figures/fig{N}/`) compose against these primitives;
ad-hoc plots compose the same way.

```
plot/
├── primitives/      single-panel YAMLs (one !SmoothPanel2D, one !CubeStackPanel, ...)
├── compose/         multi-panel composers (rows, headers, mvp scatters, pred-vs-gt combos, ...)
├── entry/           multi-figure entry points (dataset_prediction, benchmark_summary, ...)
├── defaults/        preset bundles (paper_ns, paper_nsml, distribution, ...)
├── broodmon/        parallel launchers (broodmon driver YAMLs)
├── validation/      validation-specific plots (quantile coverage, ...)
└── profile/         profiling configs (pyinstrument launchers)
```

## Composition pattern

A figure typically:

1. Pulls vocab in: `<<(<): !include file:$DIR/../../common/plot_vocab.yaml`
2. Loads data via the paper pipeline templates: `!paper_predict` or `!paper_data`
3. Either includes a composer (`<<: !include file:$DIR/../../plot/compose/<name>.yaml`)
   or builds its own `!Figure` body with panels imported via
   `common/jeanplot_panels.yaml` (`!SmoothPanel2D`, `!CubeStackPanel`,
   `!CircuitPanel`, `!MVPNetworkPanel`, etc.)

All loading helpers (`paper_predict`, `paper_data`, `network_plot_data`,
`load_paper_dataset`) are registered Python-side in
`biocomptools.jeanplot_panels.pipelines` and exposed via `!fn` tags
through `common/paper_pipelines.yaml`.

## What each tier owns

- **primitives/** — one panel + sensible paper defaults. Drop-in
  via `<<: !include` inside a `!Figure`'s `children`.
- **compose/** — multi-panel composers. Each builds a full `!Figure`
  given a small set of `!require`d / `!set_default`-ed inputs
  (`plot_data`, `predicted_data`, `mvp_data`, ...).
- **entry/** — the user-facing reusable jobs:
  `dataset_plot`, `dataset_prediction`, `benchmark_summary`,
  `recipe_prediction`, `innernodes` (etc.). These accept
  `--dataset-file`, `--model-path` and ship sensible defaults.
- **defaults/** — preset bundles. Layer on top of an entry point:
  `+plot/entry/dataset_prediction.yaml +plot/defaults/paper_nsml.yaml`.
- **broodmon/** — parallel-launcher YAMLs that fan out an entry point
  across a list of (model, dataset) tuples.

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
