# `figures/fig6/` — generative design (MIT letters)

Two jobs per design:
- **`design_mit_{i,m,t}.yaml`** — runs the design optimization (panel a/c/f).
- **`validate_{i,t,m}.yaml`** — measured-vs-predicted from the as-built
  circuits (panels d, e). Each loads its recipe + calibrated parquet
  directly (`FileSource`) — no SQLite DB required.

| Entry point | Manuscript role |
|---|---|
| `design_mit_i.yaml` | Design optimization for the "I" target |
| `design_mit_m.yaml` | Design optimization for the "M" target |
| `design_mit_t.yaml` | Design optimization for the "T" target |
| `validate_i.yaml` | Fig 6 d/e — I validation (2D combined panel) |
| `validate_t.yaml` | Fig 6 d/e — T validation (2D combined panel) |
| `validate_m.yaml` | Fig 6 d/e — M validation (2D combined panel; the as-built M collapsed its third cotx group to a fixed `fluo_bias`, so the network is effectively 2D) |
| `tbase.yaml` / `start.yaml` | Shared base + scaffold-include glue (consumed by `design_mit_*`) |

Architecture scaffolds, target SVGs, design-config presets, and shared
loggers live next door under `design/{architectures,targets,design_configs,common}/`.
Published selected runs are archived under `design/selected_runs/`.

## Run

```bash
# ~10-30 min on GPU; re-runs are stochastic
biocomp-design +figures/fig6/design_mit_i.yaml
biocomp-design +figures/fig6/design_mit_t.yaml
biocomp-design +figures/fig6/design_mit_m.yaml

# Validation against measured data — one per letter
jeanplot +figures/fig6/validate_i.yaml
jeanplot +figures/fig6/validate_t.yaml
jeanplot +figures/fig6/validate_m.yaml
```

The validation outputs land under
`design/selected_runs/validation_plots/<designer_signature>/pdf/<letter>/`.
