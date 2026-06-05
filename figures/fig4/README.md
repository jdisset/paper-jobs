# `figures/fig4/` — compositional circuits

Each entry yaml renders **one** combined figure: network schematic + circuit +
ground-truth + prediction + per-network MVP (`mode=compact`, the 5-panel
default). The correct model is pinned per entry; no `++model_path=` needed on the
CLI. Mode is overridable — `++mode=full` for the busy row (adds blurb /
noise-floor), `++mode=data` for schematic + circuit + ground-truth only.

| Entry point | Subpanel | Pinned model |
|---|---|---|
| `dualRegion.yaml` | a / c+d — dual region TL-BR (rep: 2023-10-31 primary) | `models/generalization/SN.bestmodel.pickle` |
| `dualRegion_BLTR.yaml` | a / c+d — dual region BL-TR + bias | `SN` |
| `tripleRegion3D.yaml` | b / c+d — triple region 3D | `SN` |
| `tripleRegion2D.yaml` | b / c+d — triple region 2D + bias | `SN` |
| `cascades_1D.yaml` | **e / g+h — cascade panel** (1D dose-response slices) | `SMN` (default; eRMSE-best `S` is degenerate/flat — see note) |
| `cascades.yaml` | superseded compact 2D view (broken for the 3-input net) | `SMN` |
| `cascades_1D_multi.yaml` | e / g+h — cascade 1D both orderings (SI) | `SMN` |
| `bandpass.yaml` | f / g+h — bandpass BL-TR (right, Lbl) | `SMLcLbrN` |
| `bandpass_TLBR.yaml` | f / g+h — bandpass TL-BR (left, Lbr) | `SMLcN` |

Model pins were selected systematically: for each recipe, the lowest mean-eRMSE
model among the generalization-family subsets *strictly below the recipe's
topology class* (region=M → {S,N}; cascade=Lc → {S,N,M}; bandpass-left=Lbr →
{S,N,M,Lc}; bandpass-right=Lbl → {S,N,M,Lc,Lbr}). Each panel is shown on the
biological replicate where that model predicts best; per-recipe eRMSE,
cell-noise and rep-noise are reported in SI. See the decision table in
`biocomp-devbook/claude/tmp/fig4_decision_table.md`.

**Cascade exception:** eRMSE alone is *not* a safe selector for the 1D cascade
dose-response — the eRMSE-best `S` flatlines the X1 response (fitting only the X2
baseline) for a low error but no cascade behavior. `SMN` (and `M`) recover the
downward repression; the pin is `SMN`. All fig4 model pins are well-converged
(training loss ≤1.4× the 63-model median); the one badly-converged model
(`SMLbrN`, 110× median) is excluded from candidate sets.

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
written under `$BIOCOMP_ROOT/Plots/<mode>/<model_signature>/pdf/<dataset_name>/`
(`<mode>` = `compact` by default; override the base dir with `-o <path>`).

## How this is wired

Each entry composes on `plot/jobs/dataset.yaml` via the local `_panel.yaml`
skeleton, which `!set_default mode: compact` (overridable). The entry
!defines the (experiment, recipe) selector as an inline `!DBSource` and the
per-panel `vlims/xlims/ylims/...`; the `compact` bundle
(`[diagram, circuit, ground_truth, prediction, mvp_row]`, SSOT in
`common/plot_modes.yaml`) and everything else (figure layout, panel styles,
dim-aware 2D/3D dispatch) flow from the shared primitive.

The row itself is composed declaratively from `!Paper*` objects in
`plot/fragments/per_network_row.yaml` (no `*_overrides` dicts, no composer). Axis
lims (`xlims/ylims/zlims/vlims`) are owned by the theme cascade
(`common/theme.yaml`); GT/prediction surfaces are tuned independently by a
`theme_overrides` rule keyed on the surface `id`:

```yaml
!define theme_overrides:
  SmoothPanel2D[id=prediction]:     { vlim_quantiles: [0.05, 0.95] }   # 2D surface
  "[id=prediction] CubeStackPanel": { vlims: [0.2, 0.9] }              # 3D cube
```

The circuit renders in the paper style (`PaperCircuit`, with `X₁/X₂` input tags).

## Caveats

- **`cascades_1D.yaml` and `cascades_1D_multi.yaml` are unchanged** —
  they use custom 1D-slice overlays with hand-tuned labels that don't
  map cleanly to `dataset_prediction`'s auto-panel dispatch. Convert
  them later if a 1D mode is added upstream.
- **Mode defaults to `compact`** but is a real knob: `++mode=full` for the
  busy row (adds blurb + noise-floor), `++mode=data` for schematic + circuit +
  ground-truth, or the `++panels='[...]'` escape hatch for an arbitrary panel set.
