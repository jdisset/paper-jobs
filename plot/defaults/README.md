# `plot/defaults/` — preset parameter bundles

Each file in this directory is a small mapping of overrides for the
sampling / variational knobs that `_templates/load_prediction.yaml`
exposes. Layer one into an entry-point job (or into a CLI invocation)
instead of writing a new `*_default.yaml` wrapper.

## Available presets

| File | Intent |
|------|--------|
| `distribution.yaml` | Distributional (energy-score) models. Normal z, variational off. |
| `deterministic.yaml` | Regression-only / deterministic models. |

## Using a preset

**In a job file (layer as a default):**

```yaml
<<{+<}: !include file:defaults/distribution.yaml
```

The `{+<}` merge lets user CLI overrides still win (`++z_value=uniform`).

**From the CLI (one-off):**

```bash
biocomp-plot +plot/dataset_prediction.yaml \
  +plot/defaults/distribution.yaml \
  ++model_name=my-model ++dataset_file=...
```

## Adding a new preset

1. Write a small YAML with just the keys that differ from the built-in
   defaults in `_templates/load_prediction.yaml`.
2. Keep it flat — presets are composed, not hierarchical.
3. Add a row to the table above.
