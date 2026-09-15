# SI uORF matrices — subset-trained predictions

For each ERN (**Pgu, CasE, Csy4**) this renders the single-node uORF **matrix** (a 9×9 grid of
circuits: x = uORFs on the ERN side, y = uORFs on the target side; each cell is one circuit's
response surface) as:

1. the **experimental data** matrix (xp data, no model), and
2. the **prediction** matrix of each model trained on a sparse subset of the matrix —
   **single bottom-left corner**, **triple corner**, and **diagonal**.

3 ERN × (1 data + 3 models) = **12 figures**. This mirrors Fig 3a/b and reuses its matrix body
(`figures/fig3/_matrix_base.yaml`); it only turns on the gRMSE summary add-ons.

## What each prediction figure shows

- a two-line **figure title** (suptitle): `Predictions for single-node uORF weight modulation of
  {ERN}` + `(training set = all uORFs with a fluorescence marker + {bottom left corner / three
  corners / diagonal} of the matrix)`. The experimental-data figures use the one-line
  `Experimental Data for single-node uORF weight modulation of {ERN}`.
- **avg-gRMSE pill** (green) hugging the top of the matrix — the mean per-cell gRMSE.
- the **square matrix** of predicted response surfaces in **`bc_blues`** (cells share the standard
  smooth2d settings — only the colormap is overridden). Rows and columns are equal-size (square).
- a **coral dashed outline** of the cells the model was *trained* on (single corner / 3 corners /
  diagonal) — auto-detected, see "Training outline" below.
- a **per-cell gRMSE "distance matrix"** in the **right margin, below the colorbar** (`bc_reds`, one
  pixel per cell, same layout, its own thin colorbar), fixed to a **0 → 0.1** scale so every error
  map is comparable across ERNs and training subsets.

Data and prediction share the **same within-cell input-axis order** — `input_order: [[0,1]]` here
(x↔y swapped vs fig3's `[[1,0]]`), applied to BOTH so the two are axis-for-axis comparable. The
experimental-data figures show just the matrix + title (no model → no gRMSE → no pill/heatmap/outline).

## The models (full minus the obvious — sparse matrix training)

Subset models live at
`$BIOCOMP_ROOT/Models/20250630-<subset><ern>-001/training/*.bestmodel.pickle`
(one pickle per dir; `build_plan.py` globs it, so the model-name hash is never transcribed).

| subset | dir token | cells trained on |
|---|---|---|
| single bottom-left corner | `minimal` | `(0,0)` |
| triple corner | `3corners` | `(0,0), (0,8x), (8x,0)` |
| diagonal | `diagonal` | `(0,0),(1w,1w),(1x,1x),…,(8x,8x)` (9 cells) |

Matrix experiments (resolved via `common/data/ern_experiments.yaml`): Pgu `.*MatrixPgu`,
CasE `2023-02-16_Matrix`, Csy4 `.*MatrixCsy4`. uORF axis values: `[0,5,10,20,30,40,50,60,80]`.

## Run it

```bash
python SI/uorf_matrices/build_plan.py            # resolve the 9 models + 3 data entries → plan
python SI/uorf_matrices/build_plan.py 60         # optional: lower grid_resolution (default 100)
broodmon +SI/uorf_matrices/run.yaml              # render all 12 (PDF + SVG → out/<ern>/)
broodmon +SI/uorf_matrices/run.yaml --execution.parallelism 4
broodmon +SI/uorf_matrices/run.yaml ++select_stems='[pgu_diagonal, csy4_data]'   # a subset
```

Outputs land in `SI/uorf_matrices/out/<ern>/<stem>.{pdf,svg}` (stems: `<ern>_{data,single,triple,diagonal}`).

## Layout

```
SI/uorf_matrices/
├── matrix_si.yaml        thin job: gRMSE add-ons on, layered over figures/fig3/_matrix_base.yaml
├── build_plan.py         globs the 9 subset models + 3 data entries → plan.generated.yaml
├── run.yaml              broodmon launcher: one job per figure (reads the plan)
├── plan.generated.yaml   GENERATED: one entry per figure (full jeanplot arg list)
└── out/<ern>/            GENERATED outputs (+ out/_broodmon/)
```

## Training outline — how it's auto-detected

The subset `.bestmodel.pickle` files don't carry a `training_dataset`, so `matrix_predict`
(`biocomptools/jeanplot_panels/pipelines.py`) recovers the trained cells from the model's sibling
`metadata.json` `training_set` (intersecting its network names with the matrix cells), stamps each
prediction cell's `metadata['matrix_trained']`, and `UORFMatrixFigure` outlines those. Override
with an explicit `++annotate='[[0,0],[80,80]]'` (uORF-value cells). The add-ons are panel knobs on
`_matrix_base` — `grmse_pill`, `show_grmse_heatmap`, `grmse_vmax` (this job pins `0.1`), `cell_cmap`
(`bc_blues` here), `matrix_title`, and `square_matrix` (on by default) — all off/neutral by default
so Fig 3a/b render unchanged.
