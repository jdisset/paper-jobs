# `plot/fragments/` — includable partials

**Preset parameter bundles** (`distribution.yaml`, `deterministic.yaml`,
`paper_ns*.yaml`, …) — small flat override mappings for the sampling / variational
knobs (see "Available presets" below).

> The per-network panel **columns** used to live here as `per_network_row.yaml`. They
> are now inlined into the row body `plot/templates/dataset_row.yaml` (which had to
> become a self-contained, all-`!each` cell list so it can be **direct-value-included**
> per row without a `<<{+<}` deep-merge — see that file's header for why merge-includes
> alias every row to the last network). See `plot/templates/README.md`.

Each preset is a small mapping of overrides for the sampling / variational knobs
that `dataset_prediction.yaml` exposes (the underlying `load_pred` pipeline is in
`biocomptools.jeanplot_panels.pipelines`, surfaced as `!load_pred` via
`common/pipelines.yaml`). Layer one into an entry-point job (or into a CLI
invocation) instead of writing a new `*_default.yaml` wrapper.

## Available presets

| File | Intent |
|------|--------|
| `distribution.yaml` | Distributional (energy-score) models. Normal z, variational off. |
| `deterministic.yaml` | Regression-only / deterministic models. |
| `paper_designer.yaml` | Default presets for the paper's designer model. |
| `paper_ns.yaml`, `paper_nsm.yaml`, `paper_nsml.yaml`, `paper_nsmlclbl.yaml`, `paper_nsmlclbr.yaml` | Per-paper-model presets (sampling knobs tuned for each forward model). |

## Using a preset

**From the CLI (one-off):**

```bash
biocomp-plot +paper-jobs/plot/dataset_prediction.yaml \
  +paper-jobs/plot/fragments/distribution.yaml \
  -d paper-jobs/data/basic_sets/1_Single_CasE_no_ratios.yaml \
  -m my-distributional-model
```

**Layered into a job file (as a default):**

```yaml
<<{+<}: !include file:defaults/distribution.yaml
```

The `{+<}` merge lets user CLI overrides still win
(`++z_value=uniform`, `--seed=42`).

## Adding a new preset

1. Write a small flat YAML with just the keys that differ from the
   defaults set in `dataset_prediction.yaml`.
2. Keep it flat — presets are composed, not hierarchical.
3. Add a row to the table above.
