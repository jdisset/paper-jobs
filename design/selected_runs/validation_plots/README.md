# `design/selected_runs/validation_plots/` — Fig 6 measured-vs-predicted

Rendered PDFs comparing the **experimentally measured** fluorescence
output of each selected MIT-letter design to the **designer-model
prediction** on the as-built circuit.

Two layouts, one per job — both produced by figure entry points under
`figures/fig6/`:

- **I and T** (effectively 2D designs) → `*_combined_pred.pdf`:
  side-by-side ground truth / prediction heatmaps. The archived PDFs
  came from a combined `validate_it` job; that job is now split into the
  per-letter `figures/fig6/validate_i.yaml` and `validate_t.yaml`.
- **M** (3-input design) → `*_pred_slices.pdf`: top grid = measured,
  bottom grid = predicted, each a 3 × 3 matrix of 2D z-slices across
  the mMaroon1 axis. Rendered by `figures/fig6/validate_m.yaml`. Axes
  are forced to `(x=mKO2, y=eBFP2, z=mMaroon1)` via `input_order` so
  they match the M scaffold convention.

```
validation_plots/
└── <model_signature>/
    ├── 2026-02-15_finaldesigns_I_1_<markers>_combined_pred.pdf
    ├── 2026-02-15_finaldesigns_T_1_<markers>_combined_pred.pdf
    └── 2026-03-28_grant2_m_M_singlenode_export_<markers>_pred_slices.pdf
```

`<model_signature>` is the signature of `paper-jobs/models/designer.pickle`
(`nondentalissa-blackeredisplan-consiblenessoriza` at time of writing) —
the plot entry points append it so the same validation set plotted with
a different model lands in a sibling directory.

## Regenerating

These are `jeanplot` figures (not `biocomp-plot`, the legacy engine, which
can't resolve jeanplot panel types). One job per letter:

```bash
jeanplot +figures/fig6/validate_i.yaml   # I (2D)
jeanplot +figures/fig6/validate_t.yaml   # T (2D)
jeanplot +figures/fig6/validate_m.yaml   # M (z-slice grid)
```

Each job bundles the designer model and this output directory. The jobs are
DB-free: each pins its calibrated parquet directly via `data_file`
(`FileSource`), so there is no `++dataset_file=` selector to override; to
validate a different build, swap `recipe_file` / `data_file` in the per-letter
YAML.

## Provenance

- **Recipe**: each plot's left panel comes from the measured parquet
  file of the DB recipe listed in `data/selected_designs/README.md`,
  verified structurally-equivalent to the selected-run YAML under
  `mit_{i,t,m}/`.
- **Prediction**: same input grid, prediction computed by
  `paper-jobs/models/designer.pickle`.
- **Rescaling**: outputs are in raw fluorescence units (rescaled from
  latent); axis limits are in 0–1 latent space before the rescale.
