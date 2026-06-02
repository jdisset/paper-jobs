# Biological + technical replicates (paper-jobs/data/replicates)

22 replicate groups covering 70 biological and 4 technical-only runs. Each
group is a set of structurally-identical recipes (marker-blind fingerprint;
fluorophore-only differences are normalised) measured under different
experiments (`xp`) — biological replicates — or rerun within the same
experiment (`raw_basename`) — technical replicates.

## Layout

| Path | Purpose |
|------|---------|
| `selectors/<gid>.yaml` | One `!CleanupFilter` per group — usable as `dataset_file` for `biocomp-train`, `biocomp-plot`, `biocomp-check`. |
| `all_bio.yaml` | `!NetworkSetUnion` over all 20 groups with biological replicates. |
| `all_tech.yaml` | `!NetworkSetUnion` over the 2 tech-only groups. |
| `all.yaml` | `!NetworkSetUnion` over all 22 groups. |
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
`biocomp-devbook/claude/tmp/generate_selectors.py` (which writes into this
directory directly). Fingerprinting:

- ephemeral fields (`name`, `metadata.short_name`) stripped before hashing;
- any fluorescent marker token replaced with `__FLUO__` (longest-first
  case-insensitive boundary regex over `partsdb.fluo_marker`) so that
  color-swapped variants of the same circuit register as equivalent;
- biological vs technical classification per ordered pair: different `xp`
  → biological; same `xp` + different `raw_basename` → technical.
