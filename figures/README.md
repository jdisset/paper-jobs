# `paper-jobs/figures/` — manuscript figures, one dir per figure

Each `fig{N}/` is a self-contained reproducibility surface for one
figure of the paper. Files are entry points for `jeanplot` or
`biocomp-plot` / `biocomp-design` runs; supporting recipes /
architectures / data selectors live in their canonical sibling dirs
(`data/`, `design/architectures/`, `models/`).

| Dir | Manuscript figure | Key entry points |
|-----|-------------------|------------------|
| `fig1/` | Fig 1 — building blocks (uORF matrix sub-panels) | `matrix_heatmap.yaml`, `matrix_gradient.yaml`, `matrix_slices.yaml` |
| `fig3/` | Fig 3 — uORF tuning matrix (single-node) | `matrix_pgu.yaml`, `matrix_case.yaml`, `matrix_csy4.yaml`, `uorfmatrix.yaml` |
| `fig4/` | Fig 4 — compositions (dual / triple / cascade / bandpass) | `dualRegion.yaml`, `tripleRegion3D.yaml`, `cascades.yaml`, `bandpass.yaml`, ... |
| `fig5/` | Fig 5 — modules + generalization | `measured_vs_predicted.yaml`, `benchmark.yaml`, `innernodes.yaml`, `analysis/{extract,plot}.yaml` |
| `fig6/` | Fig 6 — generative design | `design_mit_{i,m,t}.yaml`, `validate_it.yaml`, `validate_m.yaml` |

## Composition

Figure YAMLs are **entry points** — they pin a target dataset/recipe
and inherit from the reusable plot library:

```yaml
<<(<): !include file:$DIR/../../common/plot_vocab.yaml      # paper-wide vocab
<<(<): !include file:$DIR/../../common/paper_pipelines.yaml  # paper_data, paper_predict
# then either define your own !Figure inline, or merge in a composer:
<<: !include file:$DIR/../../plot/compose/pred_combined.yaml
```

The single-figure entry points usually call one of:
- `paper_data` / `paper_predict` (load PlotData with or without a model)
- A panel preset from `plot/primitives/`
- A multi-panel composer from `plot/compose/`

## Running

Each Fig YAML's first comment line is its CLI:

```bash
jeanplot +figures/fig4/dualRegion.yaml ++model_path=models/generalization/SN.bestmodel.pickle
jeanplot +figures/fig4/dualRegion.yaml ++mode=data
biocomp-design +figures/fig6/design_mit_i.yaml
biocomp-plot   +figures/fig6/validate_it.yaml
```

The Fig 4 panels accept `++mode=prediction|data` — same YAML renders
both the prediction (c/g) and experimental (d/h) rows.
