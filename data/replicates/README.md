# Biological + technical replicates (paper-jobs/data/replicates)

Replicate groups: a set of structurally-identical recipes (marker-blind
fingerprint; fluorophore-only differences are normalised) measured under
different experiments (`xp`) — biological replicates — or rerun within the same
experiment (`raw_basename`) — technical replicates.

**HEK-only.** `groups_metadata.yaml` is the **HEK293FT** canonical file. Cell
line is part of the fingerprint (the crawler stamps `recipe.cell_type` from the
experiment's `cell_line`, see `biocomptools.toollib.models.canonical_cell_type`),
so each group is single-line by construction; the generator's HEK-only filter
keeps only HEK groups here. Cross-cell-line groups (HEK / ARPE-19 / CHO) live in
`data/cell_types/repro/crossline_groups.yaml`, generated separately.

`groups_metadata.yaml` also carries a few **curated figure groups** (the `0xx_*`
cascade / bandpass repeat pairs, e.g. `026_cascade_pgu_case`) that the figure
rep-info consumer (`replicate_info_for`, matched by `recipe_name` prefix) reads
but that the auto-generated `selectors/` + unions do not cover.

## Layout

| Path | Purpose |
|------|---------|
| `selectors/<gid>.yaml` | One `!CleanupFilter` per group — usable as `dataset_file` for `biocomp-train`, `biocomp-plot`, `biocomp-check`. |
| `all_bio.yaml` | `!NetworkSetUnion` over the groups with biological replicates. |
| `all_tech.yaml` | `!NetworkSetUnion` over the tech-only groups. |
| `all.yaml` | `!NetworkSetUnion` over all auto-generated groups. |
| `groups_metadata.yaml` | Per-group metadata consumed by `special_study/replicate_metrics.yaml`. Lists `short_name`, fingerprint, runs (xp / raw_basename / recipe / calibration), and pair counts. |

## Validate

```bash
biocomp-check --dataset paper-jobs/data/replicates/all_bio.yaml
biocomp-check --dataset paper-jobs/data/replicates/selectors/004_highpass_case_fbd0157c.yaml
```

## σ_repeat per group

Single group:

```bash
biocomp-plot +paper-jobs/special_study/replicate_metrics.yaml \
  ++group_id=001_single_case_21dd83bc
```

All groups in parallel:

```bash
broodmon +paper-jobs/special_study/replicate_metrics_broodmon.yaml
```

Outputs land in `$BIOCOMP_ROOT/Plots/replicates/<gid>/`:

- `sigma_repeat.yaml` — kernel params + per-pair σ_RMSE / σ_RRE / eRMSE +
  biological / technical aggregates. Two headline numbers per kind:
  - **cell-noise** (`cell_noise`, kRMSE) = `sqrt(mean kMSE)`, the pooled
    kernel self-fit floor: irreducible within-dataset measurement noise.
  - **rep-noise** (`ermse_pooled`, bioRMSE) = `sqrt(max(0, mean xMSE −
    mean kMSE))` over biological pairs: excess of a replicate's kernel
    predicting another, above the target's own cell-noise. Same scale and
    formula as model eRMSE, so the two compare directly.
- `sigma_repeat_grid.{pdf,svg}` — N×N pair-MVP grid; cell `(i, j)` is the
  scatter of (run_j.Y, kernel_i(run_j.X)) with eRMSE / σ_RRE annotated.

## Summary table across groups

`biocomptools.toollib.replicate_metrics.write_summary(metadata, plots_dir)`
reduces the per-group `sigma_repeat.yaml` files into one row per group
(cell-noise + rep-noise), writing `summary.{md,csv}` under `plots_dir`.

## Per-run autoplots

`paper-jobs/plot/dataset_plot.yaml` is the SSOT data-only renderer; point
it at any selector to get one figure per run. Single group:

```bash
biocomp-plot +paper-jobs/plot/dataset_plot.yaml \
  -d paper-jobs/data/replicates/selectors/001_single_case_21dd83bc.yaml \
  -o $BIOCOMP_ROOT/Plots/replicates/001_single_case_21dd83bc/runs
```

All groups in parallel:

```bash
broodmon +paper-jobs/special_study/replicate_autoplots_broodmon.yaml
```

## Provenance

The selectors + metadata + unions are auto-generated from
`biocomp-devbook/claude/tmp/replicate_runs.csv` via
`biocomp-devbook/claude/tmp/generate_selectors.py`, fed by
`find_replicates_v2.py` (DB → CSVs; HEK-only by default, `--all-lines` to
include every line). Fingerprint SSOT is
`biocomptools.toollib.structkey.recipe_fingerprint`:

- cosmetic fields dropped before hashing — top-level `name`, `display_name`,
  `metadata`, `input_axes`/`input_order`/`axis_mapping`; per-unit `name`/`source`
  (so the same part under a different plasmid-name **case**, e.g. `PguR` vs
  `pguR`, fingerprints identically — slots carry the functional identity);
- any fluorescent marker token replaced with `__FLUO__` (longest-first
  case-insensitive boundary regex over the lib's `fluo_marker` parts) so that
  color-swapped variants of the same circuit register as equivalent;
- `cell_type` is **kept**, so circuits in different lines never collapse together;
- biological vs technical classification per ordered pair: different `xp`
  → biological; same `xp` + different `raw_basename` → technical.
