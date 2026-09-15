# `paper-jobs/figures/` — manuscript figures, one dir per figure

Each `fig{N}/` is a self-contained reproducibility surface for one
figure of the paper. Plot figures are `jeanplot` entry points; fig6's
design jobs use `biocomp-design`, and its validation jobs use `jeanplot`
(not `biocomp-plot`, the legacy engine, which can't resolve jeanplot
panel types). Supporting recipes / architectures / data selectors live
in their canonical sibling dirs (`data/`, `design/architectures/`, `models/`).

| Dir | Manuscript figure | Key entry points |
|-----|-------------------|------------------|
| `fig1/` | Fig 1 — building blocks | `uorf_titration.yaml` + `ratio_sweep.yaml` (d), `addition.yaml` (e), `ern_nonlinear.yaml` (f) |
| `fig3/` | Fig 3 — uORF tuning matrix (a/b here; c via `evaluate/scaling/`, d/e via `fig3/innernodes.yaml`) | `matrix.yaml ++ern_name=Pgu\|CasE\|Csy4`, `matrix_slices.yaml`, `uorfmatrix.yaml`, `ern_blocks.yaml` (SI) |
| `fig4/` | Fig 4 — compositions (dual / triple / cascade / bandpass) | `dualRegion.yaml`, `tripleRegion3D.yaml`, `cascades.yaml`, `bandpass.yaml`, ... |
| `fig5/` | Fig 5 — modules + generalization | `innernodes.yaml`, `measured_vs_predicted.yaml`, `benchmark.yaml`, `shapley.yaml`, `analysis/{extract,plot}.yaml` |
| `fig6/` | Fig 6 — generative design | `design_mit.yaml ++letter=i\|t\|m`, `validate_{i,t,m}.yaml` |

## Composition

Figure YAMLs are **entry points** — they pin model / dataset / mode
and pull paper-wide vocab + skeleton:

```yaml
<<(<): !include file:$DIR/../../common/skeleton.yaml   # vocab + pipelines + panels + defaults + theme
!define figure_dir: ${DIR}
!set_default output_stem: my_figure

# data
!define D: !paper_predict       # or !paper_data
  xp_name:    <experiment_regex>
  rcp_name:   <recipe_regex>
  model_path: ${model_path}
  mode:       ${mode}

# figure
figure: !PaperFigure
  children: [...]
```

See `common/README.md` for the full vocabulary.

## Running

Each Fig YAML's top comment lists its CLI; the canonical commands:

```bash
jeanplot +figures/fig4/dualRegion.yaml                              # prediction (panel c)
jeanplot +figures/fig4/dualRegion.yaml ++panels='[ground_truth]'   # data only (panel d)
jeanplot +figures/fig4/dualRegion.yaml ++model_path=<alt>
biocomp-design +figures/fig6/design_mit.yaml ++letter=i            # design run
jeanplot       +figures/fig6/validate_i.yaml                       # I validation
```

fig4 entries pin `mode=full` (via `plot/jobs/dataset_prediction.yaml`),
which renders the schematic + ground-truth + prediction + MVP rows in one
figure. `++mode=` is therefore not a live knob on those entries; select a
narrower panel set with `++panels='[...]'`, or layer
`+plot/jobs/dataset_plot.yaml` for a ground-truth-only render.
