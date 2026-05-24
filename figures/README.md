# `paper-jobs/figures/` — manuscript figures, one dir per figure

Each `fig{N}/` is a self-contained reproducibility surface for one
figure of the paper. Files are entry points for `jeanplot` (or
`biocomp-design` / `biocomp-plot` for the legacy fig6 jobs);
supporting recipes / architectures / data selectors live in their
canonical sibling dirs (`data/`, `design/architectures/`, `models/`).

| Dir | Manuscript figure | Key entry points |
|-----|-------------------|------------------|
| `fig1/` | Fig 1 — building blocks (ERN non-linearity) | `ern_nonlinear.yaml` |
| `fig3/` | Fig 3 — uORF tuning matrix (single-node) | `matrix_{pgu,case,csy4}.yaml`, `uorfmatrix.yaml`, `matrix_*_slices.yaml` |
| `fig4/` | Fig 4 — compositions (dual / triple / cascade / bandpass) | `dualRegion.yaml`, `tripleRegion3D.yaml`, `cascades.yaml`, `bandpass.yaml`, ... |
| `fig5/` | Fig 5 — modules + generalization | `measured_vs_predicted.yaml`, `benchmark.yaml`, `innernodes.yaml`, `analysis/{extract,plot}.yaml` |
| `fig6/` | Fig 6 — generative design | `design_mit_{i,m,t}.yaml`, `validate_{it,m}.yaml` |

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
jeanplot +figures/fig4/dualRegion.yaml ++mode=data                  # data only (panel d)
jeanplot +figures/fig4/dualRegion.yaml ++model_path=<alt>
biocomp-design +figures/fig6/design_mit_i.yaml                      # design run
biocomp-plot   +figures/fig6/validate_it.yaml                       # I+T validation
```

Most fig4 panels accept `++mode=prediction|data` — same YAML renders
both the prediction (c/g) and experimental (d/h) rows by switching
between `!paper_predict` (loads model + runs forward pass) and
`!paper_data` (ground truth only, no model needed).
