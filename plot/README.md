# `biocomp-jobs/plot/` — plotting jobs

Everything needed to generate plots from the CLI, composed from small
reusable building blocks. This directory is the user-facing surface of
the `biocomp-plot` command.

## Layout

```
plot/
├── README.md                       ← you are here
├── dataset_plot.yaml               ← entry points (what you run)
├── dataset_prediction.yaml
├── benchmark_summary.yaml
├── measured_vs_predicted.yaml
├── fluo_densities.yaml
├── innernodes.yaml
├── uorfmatrix.yaml
├── recipe_prediction.yaml
├── scaffold_circuitplot.yaml
├── validation/
│   ├── quantile_coverage.yaml
│   └── smooth_voxel_examples.yaml
├── figures/                        ← reusable Figure templates
│   ├── autofig_data.yaml
│   ├── autofig_pred_combined.yaml
│   ├── autofig_benchmark_row.yaml
│   ├── ...
│   └── tasks/ { circuit.yaml, diagram.yaml }
├── defaults/                       ← preset parameter bundles
│   ├── distribution.yaml
│   └── deterministic.yaml
├── broodmon/                       ← parallel batch launchers
│   ├── plot_all_basic_sets.yaml
│   └── plot_all_predictions.yaml
├── examples/                       ← worked examples on 2026-03-28_grant2_m
│   ├── README.md
│   └── grant2_m_dataset.yaml
└── __archived/                     ← legacy one-offs preserved for reference
```

## Three kinds of files

- **Entry points** (flat, top level): what you invoke with `biocomp-plot +...`.
  Each declares its `!require` contract at the top, uses lazy `!define` for
  model / dataset / predictor construction, then composes figures from
  `figures/`.

- **Figure templates** (`figures/`): one `!Figure` per file. Each
  declares required inputs with `!require` and renders a specific
  layout. Reused across multiple entry points via `<<: !include`.

- **Presets** (`defaults/`): small bundles of parameter overrides
  (e.g. sampling knobs for distributional models). Layer into any
  entry-point call with `+plot/defaults/<preset>.yaml`.

## Quickstart

```bash
# Plot ground-truth data for one experiment
biocomp-plot +biocomp-jobs/plot/dataset_plot.yaml \
  ++dataset_file=biocomp-jobs/train/all_architectures/basic_sets/cascade.yaml

# Plot model predictions side-by-side with ground truth
biocomp-plot +biocomp-jobs/plot/dataset_prediction.yaml \
  ++model_name=my-model \
  ++dataset_file=biocomp-jobs/train/all_architectures/basic_sets/cascade.yaml

# Same, but for a distributional model
biocomp-plot +biocomp-jobs/plot/dataset_prediction.yaml \
  +biocomp-jobs/plot/defaults/distribution.yaml \
  ++model_name=my-model \
  ++dataset_file=...
```

See `examples/README.md` for an end-to-end walkthrough on the
`2026-03-28_grant2_m` test experiment, and `biocomp-doc/howto/plotting_things.md`
for the long-form guide.

## Writing a new entry point

1. Start with a comment block documenting the CLI usage.
2. Use `!require` for inputs the user **must** provide; `!set_default`
   for everything else.
3. Load the model, dataset, and (if relevant) predictor with lazy
   `!define`. Avoid `!noconstruct` + `construct(&/…)` — it's the old API.
4. Build `figures:` with `!each` over `D` or `pred.get_data_lazy()`;
   include a template from `figures/` via `<<: !include file:$DIR/figures/...`.
5. Point `output_dir` at a `BIOCOMP_ROOT`-derived default.

If the logic is complex enough to warrant a Python side (e.g. pulling
metrics from a DB, computing deltas), write a Pydantic "data holder"
under `biocomptools/toollib/figuremakers/` and wire it in with
`!<tag>` in the YAML. That's the pattern `benchmark_summary.yaml`
uses with `!BenchmarkData`.

## Archived content

`__archived/` preserves the legacy `manual/`, `updated/`,
`charlesdesigns/`, `batch_scripts/`, paper_figs duplicates, and all
the one-off `*_default.yaml` / `*_from_file.yaml` wrappers that have
been replaced by `defaults/` + CLI overrides. See its README for
details. Nothing there is expected to work against the current
codebase — treat it as a read-only corpus for resurrecting specific
configurations if needed.
