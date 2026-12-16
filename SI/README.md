# SI — supplementary figure runs

Two independent render blocks, each a thin orchestration layer over a canonical `plot/jobs/`
entry point plus a generated plan + a broodmon launcher. Both write PDF **and** SVG.

| block | what it is | pages | entry point it wraps |
|---|---|---|---|
| **`topology_tables/`** | **the main SI block** — every recipe in the full training set as a per-topology table (`Network · Genetic circuit · Prediction · Experimental data · gRMSE matrix`), up to 4 rows/page, paginated per family, each family predicted by its "full minus this class" held-out model | **131** | `plot/jobs/dataset_table.yaml` |
| **`uorf_matrices/`** | single-node uORF 9×9 matrices per ERN (Pgu/CasE/Csy4): the data matrix + 3 sparse-subset-trained prediction matrices | **12** | `figures/fig3/_matrix_base.yaml` |

Each block has its own README with the full story. Read those before touching either.

## Circuit-response recipe tables

Run `python SI/recipe_tables/build.py /path/to/manuscript` from paper-jobs to regenerate
the composition recipe index and the two-color uORF-sum response table. Add
`--check` to verify the manuscript copies. The composition index follows the
atlas selectors and uses the archive IDs. Both tables read construct identities
and DNA amounts from the experimental Dracon recipes. The uORF table uses each
saved plot's displayed input order.

## Packaging atlas sheets for Overleaf

From the paper-jobs root, run
`python SI/pack_pdf.py --output /path/to/staging SI/out/{NS,M,Lc,Lbl,Lbr}/*.pdf`.
The staged files use lossless Flate compression. Their page boxes, vector text,
image samples and transparency masks are retained. Include the staged sheets
with the generated manuscript index.

## Where the outputs are

```
SI/out/<family>/<FAM>_p<NN>.pdf            topology tables (131 pages: NS 99 · Lc 14 · Lbl 8 · M 7 · Lbr 3)
SI/out_svg/<family>/<FAM>_p<NN>.svg        the SVG twins, own root, same render pass
SI/out/_broodmon/                          run artifacts (per-job meta.json + the composed pipeline)
SI/uorf_matrices/out/<ern>/<stem>.{pdf,svg}   uORF matrices (12: <ern>_{data,single,triple,diagonal})
SI/archive/out/                            reader-facing data archive (tag -> data + recipe)
```

`SI/` is **untracked in git** (outputs are hundreds of MB of point-cloud vector art). The inputs
(`*/build_plan.py`, `families.yaml`, `run.yaml`, the generated plans) are small and should be.

## Current state

| block | last full run | status |
|---|---|---|
| `topology_tables` | **2026-11-24** — all 131 four-row sheets, the example and the manuscript index passed | **current** |
| `uorf_matrices` | 2026-06-15 20:02–20:05 (12/12) | **stale** — same drift as below, though the fig3 matrix body moved less |

The topology tables use the
updated cross-line grouping. Every page now carries the data-ID tags and the cross-line replicate
grid; verified on `M_p02` (7-repeat cross-line row, 9-entity matrix) and `Lc_p01` / `NS_p02`.

### What the 2026-06-14 run had been missing

Kept here because the same drift still applies to `uorf_matrices`, and because it explains why the
new pages are not pixel-comparable to the old ones:

1. **Cross-cell-line replicates.** `run.yaml` gained `--rep-groups-file` +
   `++prediction_anchor_line_only=true` on 2026-06-20, *after* that run. Its commands
   (recoverable from `out/_broodmon/jobs/*/meta.json`) passed neither.
2. **Data-ID tags.** `data/idtags/idtags_lookup.csv` was first built 2026-06-29 04:08, two minutes
   before the one-off `Lbr_p01` rerun; every other page predated it. See `data/idtags/README.md`.
3. **The uniform-face DataBlock refactor** (jeanplot `a35be35`, 2026-07-03) plus the Jul 3 rewrites
   of `plot/templates/dataset_row.yaml` (+100/−16) and `plot/jobs/dataset_table.yaml` (+83/−14),
   and the Aug 18/26 changes to `common/theme.yaml`, `common/pipelines.yaml` and
   `biocomptools/jeanplot_panels/pipelines.py` (+951/−47, touching every table builder:
   `build_experimental_blocks`, `build_grmse_matrix`, `build_support_prediction`,
   `build_topology_table`, `prediction_caption`, `rep_grmse_for`, …).

The models are **not** stale: `models/generalization/*.bestmodel.pickle` unchanged since
2026-05-14, family selectors (`train/generalization/topology_classes/*`) since 2026-05-29. A
re-render is a pure plotting refresh, no retraining.

### RESOLVED 2026-08-27: `2026-07-29_HEK` is now in the cross-line rows

`2026-07-29_HEK` re-measures **exactly the 12 kernel circuits**, all calibrated and on disk under
the gap-matched `final-YF5EKX7OBZ47Q`. Until now every cross-line group carried only ONE HEK run,
from a 2023–2024 experiment, against 2026 ARPE-19 and CHO runs, so a cross-line comparison was also
a ~2-year time comparison (and the factor analysis found time gap outweighs cell line by ~10×).
It has been added:

- **`data/cell_types/repro/hek2026.yaml`** (new) — the 12 circuits from that one experiment,
  wired into `repro/all.yaml`. Resolves 12 networks; `all.yaml` goes 52 → 64.
- **`crossline_groups.yaml` regenerated** — every group gains one HEK run (HEK 1 → 2). The
  `representative_recipe` anchor is **unchanged**, so the SI's HEK prediction anchor does not move.
- **`rep_groups.generated.yaml` regenerated** — all 12 groups now carry the 2026 arm.

**Bug found and fixed on the way.** `gen_rep_groups.py` built each merged group's HEK runs from the
bio-replicate file *only* and discarded every HEK run the cross-line file knew about. That was
harmless while the two agreed, but it silently dropped the new arm for the 6 circuits that have a
bio-replicate group. The merge now unions HEK from both sources (dedup by `recipe_name` was already
downstream). Verified: all 12 groups carry `2026-07-29_HEK`.

Effect on the figure, confirmed by re-rendering `Lbr_p01`: its cross-line row goes from
**4 repeats / 6 matrix entities** to **6 repeats / 8 entities** (3 HEK, 2 ARPE-19, 1 CHO), and its
rep gRMSE moves .030 → .028. Rows outside the 12 are untouched.

Blast radius: the 12 cross-line rows live on **10 of the 76 pages** — `Lbl_p01`, `Lbl_p03`,
`Lbr_p01`, `Lbr_p02`, `Lc_p01` (2), `M_p01`, `M_p02` (2), `NS_p02`, `NS_p03`, `NS_p39`. Every other
page is unaffected by *this* change (they still change from the general stack drift above).

### Do NOT rebuild the page plan

`build_plan.py` chunks recipes into pages in raw DB iteration order, with no sort, so page
membership is not pinned. Re-resolving all five families today returns the **identical 522 recipes**
(+0 / −0 in every family, so nothing new qualifies and nothing dropped out), but NS and M come back
in a different order, which would reshuffle rows on **8 of the 76 pages** and silently change what
e.g. `NS_p23` refers to. Since membership is provably unchanged, keep the existing
`plan.generated.yaml` and `pages/` as-is. Only rebuild when a family selector or the training set
actually changes, and expect page numbering to move when you do.

## Re-running (the whole SI, from scratch)

```bash
export BIOCOMP_SQLITE_DB_PATH="$BIOCOMP_ROOT/biocomp_newnet.sqlite"   # NOT biocompdb.sqlite (empty)

# 0. refresh the data-ID tags if the DB grew (stable: existing tags never move)
python -m biocomptools.toollib.idtags_db \
  --out-csv  paper-jobs/data/idtags/idtags_lookup.csv \
  --registry paper-jobs/data/idtags/idtags_registry.json

# 1. the big table (27 min at parallelism 3, measured 2026-08-27)
python   SI/topology_tables/gen_rep_groups.py     # merged HEK ∪ cross-line grouping
#        build_plan.py deliberately NOT run — see "Do NOT rebuild the page plan" above
broodmon +SI/topology_tables/run.yaml

# 2. the uORF matrices (~5 min)
python   SI/uorf_matrices/build_plan.py
broodmon +SI/uorf_matrices/run.yaml
```

Both launchers take `++select_pages='[…]'` / `++select_stems='[…]'` for a subset, which is the
right way to eyeball one page before committing to the full sweep.

**`--headless` is required without a TTY.** Plain `broodmon +run.yaml` opens the TUI board, which
calls `termios.tcgetattr` and dies instantly with
`termios.error: (19, 'Operation not supported by device')` when stdout is not a terminal (a
backgrounded run, a script, CI). Nothing renders, so it fails clean, but add `--headless` for any
non-interactive run. The saved `out/_broodmon/pipeline.yaml` records `headless: true` for exactly
this reason.

Timings from the 2026-08-27 run: 27m15s wall for 76 pages at parallelism 3, ~60–95 s per page
(cross-line pages are the slow ones). The only console noise is a benign
`RuntimeWarning: overflow encountered in power` from `biocomp/utils.py:700`.

## Tracing a figure back to its data

Every table row's Network cell carries a **data-ID tag** as a chip under the diagram title, e.g.
`S12-K7Q/NG` = single-ERN circuit, 1 node, 2 inputs, read out on mNeonGreen. It resolves back to
the recipe / experiment / datafile through `paper-jobs/data/idtags/idtags_lookup.csv`, which is
the master (de-anonymizing) table; a public export must drop BOTH `xp_name` and `datafile_path`,
since the path embeds the experiment name.

Only measurements inside the full training condition are tagged (549 of 1314 taggable DB pairs) —
all 522 SI rows are, so nothing printed here lacks an ID. The category letter maps 1:1 onto the
table you are looking at: `Lbl`→`B`, `Lbr`→`R`, `Lc`→`C`, `M`→`M`, `NS`→`N`/`S`.

Full scheme: `biocomp-doc/structure/biocomptools/idtags.md`; the paper-jobs side:
`data/idtags/README.md`; the reader-facing archive built on it: `SI/archive/README.md`.

## Response maps, cross-cell-line sheets and topology transfer

From the paper-jobs root, run `broodmon +SI/response_figures/run.yaml --headless`.
The output directories under `SI/out` match the manuscript's figure directories.
Both ERN maps use the Fig. 1 slice template. The cross-cell-line sheets use the
SI table theme and pool measurements by cell-line key. The transfer job renders
the matrix and the bidirectional summary from one six-class fit analysis.
The formatting benchmark extracts the compiled pages at their original scale.
