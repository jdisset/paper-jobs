# `figures/fig1/` — building blocks of neuromorphic computation

Single parameterized figure showing the ERN non-linearity matrix:
- Row 1: value heatmap (with slice overlays) | gradient magnitude + arrows | 1D slice column.
- Row 2: one panel per slice value, each annotated with three dashed reference
  lines (first-10% linear fit, last-10% linear fit, secant from first to last
  sample) so non-linearity is visible at a glance.

| Entry point | Sub-panel role |
|---|---|
| `ern_nonlinear.yaml` | ERN non-linearity figure (heatmap + gradient + slice column + per-slice linearity references) |

## Running

Three invocations, one per ERN — main + 2 SI:

```bash
jeanplot +figures/fig1/ern_nonlinear.yaml ++ern=pgu    # main
jeanplot +figures/fig1/ern_nonlinear.yaml ++ern=case   # SI
jeanplot +figures/fig1/ern_nonlinear.yaml ++ern=csy4   # SI
```

`++positive_uorfs=...` and `++slice_axis={x,y,s,t}` are the other common knobs.
