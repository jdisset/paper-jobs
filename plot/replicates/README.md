# `plot/replicates/` — replicate-divergence surface plots

Ground-truth dose-response surfaces for every run in a biological-replicate
group, side by side, so replicate disagreement (the rep-noise behind
`bio_eRMSE`) is visible directly. Complements the σ_repeat **metric** study in
`special_study/replicate_metrics.yaml` (which renders the N×N pair-MVP grid +
writes `sigma_repeat.yaml`); this dir is the **surface** view of the same
groups.

| File | Role |
|---|---|
| `replicate_surfaces.yaml` | One ground-truth surface per run of a group, in a row. |

## Run

```bash
cd paper-jobs
jeanplot +plot/replicates/replicate_surfaces.yaml ++group_id=006_highpass_pgu_f46efa34
# default out: $BIOCOMP_ROOT/Plots/replicates/<group_id>/<group_id>_surfaces.pdf (+ .svg)
# or: ... -o /tmp/reps      ++output_stem=name
```

`group_id` is any selector under `data/replicates/selectors/` (drop the
`.yaml`). The `00x_single_*` / `00x_highpass_*` / `00x_lowpass_*` groups are
the single-ERN circuits closest to the uORF matrix.

## How it's wired

- Loads the group the same way as `special_study/replicate_metrics.yaml`:
  `!DBSource content: !include data/replicates/selectors/<gid>.yaml` →
  one `PlotData` per run.
- Each run renders a `!PaperSurface` (dim-auto) — the **same** ground-truth
  surface the dataset row uses, dimension-dispatched, so 2-input groups give a
  2D surface and 3-input groups (e.g. triple-region, and the highpass/lowpass
  constraint circuits) give a cube + z-slice grid.

## Iterating

Edit `replicate_surfaces.yaml` and re-run. Knobs in scope from
`common/skeleton.yaml`: `++grid_resolution=80` (fast previews; default 250),
`++panel_scale=`, `++xlims/ylims/vlims=`. Change `layout: row` → `col` to stack
runs vertically; change the `panels:` list to alter what each run shows.

## Notes

- **Non-finite data:** raw calibration can carry `-inf`/`nan` rows (e.g. the
  `2025-12-19_REPEATSv2bgrm` run). These are now dropped at the biocomp→jeanplot
  conversion (`biocomptools/jeanplot_panels/data.py::_biocomp_to_jeanplot`), so
  they no longer crash the KNN grid. Extreme **finite** outliers (that run also
  has values ~5 orders above the others) still compress the color scale and
  inflate that group's `bio_eRMSE` — a per-experiment data-quality artifact to
  be aware of when reading the number, not pure biological variation.
