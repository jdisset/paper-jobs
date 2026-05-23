# `figures/fig4/` — compositional circuits

Single-panel YAMLs, one per Fig 4 subpanel. Each accepts
`++mode=prediction|data` to render either the **predicted** (panel c/g)
or **experimental** (panel d/h) heatmap from the same job.

| Entry point | Subpanel | Model (for prediction mode) |
|---|---|---|
| `dualRegion.yaml` | a/c/d — dual region TL-BR | `models/generalization/SN.bestmodel.pickle` |
| `dualRegion_BLTR.yaml` | a/c/d — dual region BL-TR + bias | `SN` |
| `tripleRegion3D.yaml` | b/c/d — triple region 3D | `SN` |
| `tripleRegion2D.yaml` | b/c/d — triple region 2D + bias | `SN` |
| `cascades.yaml` | e/g/h — cascade 2D | `SMN` |
| `cascades_1D.yaml` | e/g/h — cascade 1D slices | `SMN` |
| `cascades_1D_multi.yaml` | e/g/h — cascade 1D both orderings overlaid | `SMN` |
| `bandpass.yaml` | f/g/h — bandpass BL-TR | `SMLcLbrN` |
| `bandpass_TLBR.yaml` | f/g/h — bandpass TL-BR | `SMLcLblN` |

`cascade_info/` holds supplementary cascade-investigation YAMLs.
`sup18_*.yaml` is a supplementary 2D view of the triple-region 3D set.

## Run

```bash
# Prediction (panels c, g)
jeanplot +figures/fig4/dualRegion.yaml \
  ++model_path=models/generalization/SN.bestmodel.pickle

# Experimental data only (panels d, h) — no model needed
jeanplot +figures/fig4/dualRegion.yaml ++mode=data
```

Both modes share the same Figure structure; the only difference is
whether `paper_predict` runs the model or short-circuits to
`paper_data` (defined in `biocomptools.jeanplot_panels.pipelines`).
