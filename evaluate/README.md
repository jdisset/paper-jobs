# `paper-jobs/evaluate/` — quantitative evaluation jobs

Dracon entry points that produce the paper's quantitative panels. Each job
writes under `paper-jobs/out/<job_name>/` (gitignored — regenerate on
demand from the canonical models + datasets shipped under
`paper-jobs/models/` and `paper-jobs/data/`).

| Job | Purpose | Output panel |
|-----|---------|--------------|
| `measured_vs_predicted.yaml` | Fig 5 measured-vs-predicted scatter for the NSML canonical forward model over the paper training set | `out/mvp/` |
| `benchmark.yaml` | Fig 5 benchmark sweep: runs `plot/benchmark_summary.yaml` for each forward model (`nsml`, `ns`, `nsm`) against `data/benchmarks/validated_designs.yaml` via broodmon | `out/benchmarks/<model>/` |
| `generalization_fold_change.yaml` | "Fold Change from Mean (Regression Loss, full)" heatmap and its sibling generalization panels (6-class / regression-loss view) | `out/generalization_fold_change/` |
| `selected_designs.yaml` | Fig 6 — measured-vs-predicted 2D panels for the I and T selected designs using the designer model. Pulls real validation data via `data/selected_designs/mit_it.yaml`. | `design/selected_runs/validation_plots/<model_signature>/` |
| `selected_designs_m.yaml` | Fig 6 — 3×3 z-slice grid (ground truth + prediction) for the M selected design. Locks axes to (x=mKO2, y=eBFP2, z=mMaroon1) to match the scaffold. | `design/selected_runs/validation_plots/<model_signature>/` |

## Running

```bash
# Fig 5 scatter
biocomp-plot +evaluate/measured_vs_predicted.yaml

# Fig 5 benchmark sweep (parallel via broodmon)
broodmon +evaluate/benchmark.yaml

# Fig 6 validation — I and T (2D combined ground-truth vs prediction)
biocomp-plot +evaluate/selected_designs.yaml

# Fig 6 validation — M (3x3 z-slice grid, correct mKO2/eBFP2/mMaroon1 axes)
biocomp-plot +evaluate/selected_designs_m.yaml

# Generalization — "Fold Change from Mean"
python ../biocomp-jobs/analysis/generalization/v2/paper_plots_v2.py \
    +evaluate/generalization_fold_change.yaml
```

CLI overrides (`++output_dir=...`, `++dataset_file=...`, `++heatmap.symlog_linthresh=...`)
layer on top of each job's defaults.

## Pattern

Each yaml here is a thin wrapper that:

1. inherits heavy defaults from a canonical SSOT (via `!include` or the
   script's auto-loaded `ConfigFile`), and
2. narrows scope + repoints `output_dir` under `paper-jobs/out/`.

Tweak the wrappers freely — the SSOT defaults they inherit from stay
untouched, so other callers keep working.
