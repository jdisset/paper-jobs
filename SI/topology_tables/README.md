# SI per-topology tables

Every recipe in the **full training set** (the `SMLcLblLbrN` model's union of
`train/generalization/topology_classes/*`), rendered as paginated per-topology tables:
**Network · Genetic circuit · Prediction · Experimental data · gRMSE matrix**, up to 4 rows per
page. One table colour + one prediction model per family.

The atlas and cross-cell-line comparison both include `plot/jobs/si_table.yaml`. This
publication profile supplies the compact z-slices, panel padding, badges and table type.
The underlying `dataset_table.yaml` owns row content, scores and the native table structure.

The full run also produces `NS/atlas_example.pdf` using its first sheet's selector, model
and first row. A final Broodmon job generates `SI/out/si_topology_tables.tex` after all sheets
finish. To refresh the index independently, run `python manuscript.py path/to/SI_Text/si_topology_tables.tex` from this directory.
Pass `--renders ROOT` when the PDFs are outside `SI/out`. The family definitions set the index order and descriptions. The page plan supplies the
counts, models and sheet order. The horizontal key reads scores, biological repeat counts and slice levels
directly from the corresponding native PDF. Place the generated PDFs
in the manuscript's `Figures/SI_Figures/SI_topology_tables/`, copy the generated index to
`SI_Text/si_topology_tables.tex`, and compile as usual.
To refresh the sample proof, run `python ../formatting_benchmark.py Main.pdf benchmark.pdf`.

**HEK has two arms (since 2026-08-27).** The canonical 2023/2024 source experiments
(`repro/hek.yaml`, still the anchor + `representative_recipe`) *and* the 2026-07-29 re-measurement
(`repro/hek2026.yaml`), which shares the `final-YF5EKX7OBZ47Q` calibration with the 2026
ARPE-19/CHO batches. Without the second arm a cross-line row was also a ~2-year time comparison,
which is the confound the factor analysis flagged. Adding it took each group from 1 to 2+ HEK runs
and moved the rep gRMSE on those 12 rows.

**Cross-cell-line replicates.** The 12 kernel circuits that were also measured in ARPE-19 +
CHO show **every line's replicate** in their Experimental cell (a per-line grid of HEK293 /
ARPE-19 / CHO aggregate blocks + a cross-line rep gRMSE pill); every other circuit is unchanged
(its HEK replicates only, no extra column). The Prediction cell **stays a same-line (HEK)
prediction** by the family's held-out model — the SI's topology-generalization message is not
diluted with cell-line transfer. This is driven by a merged rep grouping
(`rep_groups.generated.yaml`, see below) + `prediction_anchor_line_only` (a `dataset_row.yaml`
knob, on for this run). The cross-line ARPE-19 v2 batch must be in the active DB (it has been
promoted to the shared `biocomp_newnet.sqlite`).

## Previous seven-row render (2026-09-10)

That run produced **76/76 pages**. Every broodmon job reports `success` with a finish time on
**2026-08-27** between 11:22 and 11:47 (`../out/_broodmon/jobs/<stem>/meta.json`), and every
one of those commands carries both features described above:
`--rep-groups-file=rep_groups.generated.yaml` and `++prediction_anchor_line_only=true`.
`rep_groups.generated.yaml` was regenerated at 11:13 that morning and does contain the
`2026-07-29_HEK` arm, so the "settle this before re-rendering" question that used to sit here
was in fact settled by that run.

Nothing in `jeanplot`, `plot/jobs/`, `plot/templates/` or `common/` has changed since, so a
re-render is not needed. `pages/` and `plan.generated.yaml` still date from 2026-06-14; per the
warning below, leave them alone unless the DB membership actually changed, since rebuilding
renumbers pages.

Total wall cost of a full re-render: ~4800 s of job time, ~25 min at parallelism 3.

**The pages are in the manuscript** (since 2026-09-10). They are copied into
`neuromorphic_paper/Figures/SI_Figures/SI_topology_tables/` and included from
`SI_Text/si_topology_tables.tex` under the section labelled `SI:distance_matrices`. The copies
are compressed (`gs -dPDFSETTINGS=/printer`, raster images downsampled to 150 dpi), which takes
the set from 382 MB to 107 MB; the pages are ~34 in wide and land at 6.5 in on the SI page, so
effective print resolution stays near 800 dpi. **After any re-render, re-copy and re-compress**,
or the manuscript keeps the old pages.

## Families → model (the generalization scheme)

Every family is predicted by the **"full minus this class"** model — the model trained on all
atoms EXCEPT the family's own (a genuine held-out generalization test for *every* family, NS
included). The model name is derived in `build_plan.py` from `all_atoms` minus the family's
`atoms` (canonical order `S M Lc Lbl Lbr N`); SSOT: `families.yaml`.

| family | architecture | atoms held out | predicted by (full − class) | colour |
|---|---|---|---|---|
| **NS** | single ERN + no-node | `S, N` | `MLcLblLbr` | `#FFEBDA` |
| **M** | multi-node single-layer | `M` | `SLcLblLbrN` | `#F3CFBC` |
| **Lc** | cascades | `Lc` | `SMLblLbrN` | `#B7CFD6` |
| **Lbl** | bandpass (TRBL) | `Lbl` | `SMLcLbrN` | `#5F9DBB` |
| **Lbr** | bandpass (TLBR) | `Lbr` | `SMLcLblN` | `#3D65A3` |

(The gRMSE matrix's last column still includes the full `SMLcLblLbrN` model as the gold
reference next to each family's held-out predictor.)

The colour drives two things: the **header-row background** is the exact family colour (its
labels auto-contrast to white/dark for legibility), and the **page-title text** above the table
is a darkened shade of it (so the light families don't vanish on white). Each page title reads
`{family label} (page/n_pages)`.

## Run it

```bash
# 0. (Re)generate the merged rep-groups file (HEK bio reps ∪ cross-line for the ~12 kernel
#    circuits). Pure YAML merge, no DB. Rerun when groups_metadata.yaml or crossline_groups.yaml
#    changes. Pass `++rep_groups_file=` to run.yaml to opt out (HEK-only grouping).
python SI/topology_tables/gen_rep_groups.py

# 1. (Re)generate the page plan from the live DB. Resolves each family, drops recipes whose
#    parquet is missing or X-cols mismatch, chunks survivors into 7-row pages. Writes
#    pages/<KEY>_p<NN>.yaml (one DBSource content list per page) + plan.generated.yaml.
#    ⚠ SKIP THIS for a plain re-render. Pagination is raw DB iteration order with no sort, so
#    rebuilding can renumber pages even when membership is identical (as of 2026-08-27 it is:
#    522 recipes, +0/-0, but 8 of 76 pages would reshuffle rows). See ../README.md.
python SI/topology_tables/build_plan.py              # all families (~5 min: loads all X once)
python SI/topology_tables/build_plan.py M Lbr        # just these families (fast iteration)

# 2. Render every page in parallel (one broodmon job per page).
#    Add --headless for any non-TTY run (background/script/CI): the TUI board otherwise dies on
#    `termios.error: (19, 'Operation not supported by device')` before rendering anything.
broodmon +SI/topology_tables/run.yaml                            # all pages
broodmon +SI/topology_tables/run.yaml --execution.parallelism 4  # more concurrency
broodmon +SI/topology_tables/run.yaml ++select_pages='[M_p01, M_p04, Lbr_p02]'   # a subset
```

Outputs land in **two roots**, both always written from the SAME render pass (jeanplot's
`also_save_dir` just redirects the SVG twin — there is no second pass and no extra compute):

| format | path |
|---|---|
| PDF | `paper-jobs/SI/out/<family>/<stem>.pdf` |
| SVG | `paper-jobs/SI/out_svg/<family>/<stem>.svg` |

fig4 re-plots can pick recipes straight from either. Override the roots with
`++output_root=` / `++svg_output_root=`; point `svg_output_root` at `output_root` to colocate
them again. Broodmon artifacts/meta under `SI/out/_broodmon/`.

## Layout

```
SI/
├── out/                       GENERATED PDFs: <family>/<stem>.pdf (+ _broodmon/)
├── out_svg/                   GENERATED SVGs: <family>/<stem>.svg (same pass, own root)
└── topology_tables/
    ├── families.yaml             SSOT: the 5 families (selectors, model, colour, held_out)
    ├── build_plan.py             resolves families → pages/ + plan.generated.yaml (regen on data change)
    ├── gen_rep_groups.py         merges HEK + cross-line groups → rep_groups.generated.yaml (pure YAML)
    ├── rep_groups.generated.yaml GENERATED replicate grouping (HEK bio ∪ cross-line for the 12)
    ├── run.yaml                  broodmon launcher: one job per page (pdf → ../out/, svg → ../out_svg/)
    ├── pages/                    GENERATED per-page DBSource selectors (one file per page)
    └── plan.generated.yaml       GENERATED manifest: one entry per page (read by run.yaml)
```

## How it works (and why)

- **Page selectors, not index slicing.** `build_plan.py` resolves each family ONCE against
  the DB, applies the same `filter_compatible` rule the job uses, and writes each page's
  exact `{network_name, datafile_path}` list. So every page job loads only its selected recipes
  (fast) and never trips over a recipe whose calibrated parquet is missing (robust). Page
  membership is explicit and reproducible.
- **Replicates (biological only).** Each Experimental cell uses the **biological** replicates of
  a recipe — one representative run per experiment (`xp`); technical replicates (same `xp`,
  re-measurements of one biological sample) are dropped (`_biological_runs` in
  `pipelines.py`). Detected via `rep_groups.generated.yaml` (this run's grouping; pass
  `++rep_groups_file=` to fall back to the SSOT HEK `data/replicates/groups_metadata.yaml`). So
  "N repeats" and the rep gRMSE count distinct experiments, not flow re-reads. Recipes outside a
  group show their single measurement.
- **Cross-line for the 12, HEK for the rest.** `gen_rep_groups.py` upgrades the ~12 kernel
  circuits to `HEK bio reps ∪ ARPE-19 (b1+v2) ∪ CHO` (from `data/cell_types/repro/crossline_groups.yaml`)
  and passes every other HEK group through untouched, cross-line first so `replicate_info_for`
  (first-match wins) picks them. Because the Experimental cell is built **per row**
  (`build_experimental_blocks`) and the column width is the page-wide max, only a page that
  *contains* one of the 12 widens its Experimental column to fit that row's per-line grid; the
  other rows on that page show their single block in the wider cell. The Prediction support +
  model gRMSE pill are restricted to the anchor (HEK) line by `prediction_anchor_line_only`
  (the rep gRMSE pill + gRMSE matrix still span every line); a no-op for single-line rows.
- **Shared cube thresholds.** For 3D recipes, the prediction cube and every experimental cube
  resolve their `otsu` iso-level from ONE shared reference (the pooled measured support), so they
  clip at the same threshold and stay visually comparable (otsu is bistable per-cube). The
  network schematic uses `X_1/X_2/…` input labels (display order, matching the circuit), drops
  the "Layer N" headers, and draws UNIFORM edge thickness (`variable_thickness` is off as of
  2026-09-15, in `plot/templates/dataset_row.yaml`).
- **Data-ID tag.** Each row's Network cell carries a tag as a chip UNDER the diagram title, e.g.
  `S12-K7Q/NG` (category + nodes + inputs · circuit · readout, plus `.2` for a repeat) — a stable
  anonymizing reference for that `(network, datafile)` pair. It resolves back to the recipe /
  experiment / datafile via `paper-jobs/data/idtags/idtags_lookup.csv`. Regenerate in two steps:
  `python paper-jobs/data/idtags/gen_classes.py`, then `python -m biocomptools.toollib.idtags_db
  --classes …`. See `biocomp-doc/structure/biocomptools/idtags.md`.
- **Regenerate** the plan whenever a family selector, the DB, or a model pickle changes.
  `build_plan.py M` rewrites just the M pages and merges into the existing manifest.

## Counts (as of the last plan; NS skips NoiseFloor recipes with missing parquets)

NS 396 → 99 pages · M 28 → 7 · Lc 54 → 14 · Lbl 32 → 8 · Lbr 12 → 3 (131 pages total).
