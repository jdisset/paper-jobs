# `design/selected_runs/validation_plots/` — Fig 6 measured-vs-predicted panels

Rendered PDFs comparing the **experimentally measured** fluorescence
output of each selected MIT-letter design to the **designer-model
prediction** on the as-built circuit.

Two layouts, one per job:

- **I and T** (effectively 2D designs) → `*_combined_pred.pdf`:
  side-by-side ground truth / prediction heatmaps
  (template: `plot/figures/autofig_pred_combined.yaml`).
- **M** (3-input design) → `*_pred_slices.pdf`:
  top grid = measured, bottom grid = predicted, each a
  3 × 3 matrix of 2D z-slices across the mMaroon1 axis
  (template: `plot/figures/autofig_pred_slices.yaml`). Axes are
  forced to (x = mKO2, y = eBFP2, z = mMaroon1) via
  `input_order` in `evaluate/selected_designs_m.yaml` so they match
  the M scaffold convention.

Directory layout:

```
validation_plots/
└── <model_signature>/
    ├── 2026-02-15_finaldesigns_I_1_<markers>_combined_pred.pdf
    ├── 2026-02-15_finaldesigns_T_1_<markers>_combined_pred.pdf
    └── 2026-03-28_grant2_m_M_singlenode_export_<markers>_pred_slices.pdf
```

The `<model_signature>` subdir is the signature of
`paper-jobs/models/designer.pickle`
(`nondentalissa-blackeredisplan-consiblenessoriza` at time of writing)
— it's appended by the plot entry points so the same validation set
plotted with a different model stays in a sibling directory.

## Regenerating

```bash
biocomp-plot +evaluate/selected_designs.yaml      # I and T (2D combined_pred)
biocomp-plot +evaluate/selected_designs_m.yaml    # M (3D z-slice grid)
```

Each job bundles the designer model, its matching dataset selector(s)
in `data/selected_designs/`, and this output directory. To regenerate
I or T alone:

```bash
biocomp-plot +evaluate/selected_designs.yaml \
  ++dataset_file=data/selected_designs/mit_i.yaml
```

## Provenance

- **Recipe**: each plot's left panel comes from the measured parquet
  file of the DB recipe listed in
  `data/selected_designs/README.md`, which has been verified
  structurally-equivalent to the selected-run YAML in the sibling
  `mit_{i,t,m}/` directory.
- **Prediction**: same input grid, prediction computed by the model in
  `paper-jobs/models/designer.pickle`.
- **Rescaling**: outputs are in raw fluorescence units (rescaled from
  latent); axis limits in 0–1 latent space before the rescale.
