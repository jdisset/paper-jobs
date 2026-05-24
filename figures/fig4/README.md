# `figures/fig4/` — compositional circuits

Each entry yaml renders **one** combined figure containing schematic +
ground-truth + prediction + per-network MVP (`mode=full` from
`plot/entry/dataset_prediction.yaml`). The correct model is pinned per
entry; no `++model_path=` needed on the CLI.

| Entry point | Subpanel | Pinned model |
|---|---|---|
| `dualRegion.yaml` | a / c+d — dual region TL-BR | `models/generalization/SN.bestmodel.pickle` |
| `dualRegion_BLTR.yaml` | a / c+d — dual region BL-TR + bias | `SN` |
| `tripleRegion3D.yaml` | b / c+d — triple region 3D | `SN` |
| `tripleRegion2D.yaml` | b / c+d — triple region 2D + bias | `SN` |
| `cascades.yaml` | e / g+h — cascade 2D | `SMN` |
| `cascades_1D.yaml` | e / g+h — cascade 1D slices (legacy 1-panel format) | `SMN` |
| `cascades_1D_multi.yaml` | e / g+h — cascade 1D both orderings (legacy) | `SMN` |
| `bandpass.yaml` | f / g+h — bandpass BL-TR | `SMLcLbrN` |
| `bandpass_TLBR.yaml` | f / g+h — bandpass TL-BR | `SMLcLblN` |

`cascade_info/` holds supplementary cascade-investigation YAMLs.
`sup18_tripleRegion3D_2Dplot.yaml` is the SI Fig 18 single-slice view of
the triple-region 3D set.

## Run

```bash
# One panel
jeanplot +figures/fig4/dualRegion.yaml

# All panels in parallel via broodmon
broodmon +figures/fig4/run.yaml
```

The output PDF is named `<experiment>_<recipe>_<input-axes>.pdf` and
written under `$BIOCOMP_ROOT/Plots/full/<model_signature>/pdf/<dataset_name>/`
(override the base dir with `-o <path>`).

## How this is wired

Each entry composes on `plot/entry/dataset_prediction.yaml` via the local
`_panel.yaml` skeleton. The entry !defines the (experiment, recipe)
selector as an inline `!DBSource` and the per-panel `vlims/xlims/ylims/...`;
everything else (figure layout, panel styles, MVP, schematic, blurb) flows
from the shared primitive.

## Caveats

- **`cascades_1D.yaml` and `cascades_1D_multi.yaml` are unchanged** —
  they use custom 1D-slice overlays with hand-tuned labels that don't
  map cleanly to `dataset_prediction`'s auto-panel dispatch. Convert
  them later if a 1D mode is added upstream.
- **Mode is locked to `full`** by `dataset_prediction.yaml`. For a
  ground-truth-only render of the same dataset, layer
  `+plot/entry/dataset_plot.yaml` separately (or set
  `++panels='[ground_truth]'`).
