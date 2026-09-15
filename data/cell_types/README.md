# Cell-type data selectors (ARPE-19 / CHO)

`!NetworkSet` selectors for the 2026-05-25 cross-cell-type experiments — the SSOT for
the cell-type transfer study (`train/cell_types/`). Every circuit is HEK-architecture-
matched: it shares a recipe `display_name` with a HEK experiment, so each ARPE-19/CHO
circuit has a HEK twin and cell line is the only variable. The atoms stamp
`cell_type: ARPE19|CHO` onto every built network (drives the `cell_type` context
embedding + line assertion).

Independently, the DB crawler now stamps `recipe.cell_type` from the experiment's
`cell_line` (`biocomptools.toollib.models.canonical_cell_type`: `HEK293`→`HEK293FT`,
`ARPE19`/`CHO`/`iPS11` pass through), so every recipe carries its physical line even
without a selector — this is what keeps the replicate fingerprint
(`data/replicates/`) line-distinct. Note `2026-06-04_ARPE19v2/experiment.json5` was
mislabeled `cell_line: HEK293` (copy-paste); corrected to `ARPE19`.

Everything sits on the same absolute calibrated fluo scale, so the `_Y` set's eYFP
reporter is **not** a confound — it counts as ordinary single-ERN data.

## Atoms (`atoms/`)

| File | Rows | Content |
|------|------|---------|
| `{arpe19,cho}_main.yaml` | 12 | the full `2026-05-25_{ARPE19,CHO}` panel (eBFP2/mKO2/mMaroon1 in, mNeonGreen out) |
| `{arpe19,cho}_Y.yaml` | 3 | `*_Y` single-ERN circuits (one of each ERN, varied uORFs), eYFP reporter |
| `{arpe19,cho}_cascades.yaml` | 2 | the 2 two-ERN cascades (`CascadeCasECsy4`, `CascadeCasEPgu`) |
| `{arpe19,cho}_main_singles.yaml` | 3 | the 3 main single-ERN circuits (`*_out_1_1`: CasE/Csy4/Pgu) |

The 12-circuit main panel per line: 3 single ERN (`*_out_1_1`), 2 cascade, 2 dual-region,
1 triple-region, 4 bandpass. Same 12 architectures in ARPE-19 and CHO (+ 3 `_Y` = 15 total).

## Study sets

| File | Rows | Content |
|------|------|---------|
| `{arpe19,cho}_all.yaml` | 15 | `union(main, Y)` — the full line |
| `{arpe19,cho}_single.yaml` | 6 | `union(main_singles, Y)` — the **single-node anchors** for `train/celltype_generalization` (Arms A/B) |
| `eval_full_cho/`, `eval_full_arpe19/` | 15 / 15+8 | per-line eval dirs (full line) for `biocomp-eval --eval-datasets`; `eval_full_arpe19/` adds the v2 batch, pooled per architecture at aggregation |
| `{arpe19,cho}_partial.yaml` | 5 | `union(Y, cascades)` — the **few-shot set** seen for the held-out line B |
| `{arpe19,cho}_remaining.yaml` | 10 | `all − partial` — the **held-out eval set** (3 main singles, 2 dual-region, 1 triple, 4 bandpass) |
| `hek_full.yaml` | ~569 | alias of the `SMLcLblLbrN` generalization condition — the HEK training corpus |
| `remaining/{arpe19,cho}.yaml` | — | thin wrappers so `biocomp-eval --eval-datasets` (globs a directory) can target the held-out sets |
| `hek/hek.yaml` | ~569 | thin wrapper (eval dir) aliasing `hek_full`, for the HEK-regression check (`train/cell_types/eval_hek.sh`) |

## Reproducibility selectors (`repro/`)

The cross-line reproducibility study's SSOT (`figures/fig5/celltype/reproducibility`), unioned by
`repro/all.yaml` (64 networks):

| file | n | content |
|---|---|---|
| `hek.yaml` | 12 | the kernel's HEK twins, each from its canonical 2023–2024 source experiment. The **anchor**: `representative_recipe` in the generated groups comes from here |
| `hek2026.yaml` | 12 | `2026-07-29_HEK`, the same 12 circuits re-measured on the **same `final-YF5EKX7OBZ47Q` calibration as the 2026 ARPE-19/CHO batches**. Without it every cross-line comparison also spans ~2 years, and time gap outweighs cell line ~10× |
| `arpe19.yaml` / `arpe19v2.yaml` | 12 / 16 | batch 1, and the 2026-06-04 re-measurement of 8 circuits in within-batch duplicate |
| `cho.yaml` | 12 | single batch (so no within-CHO floor) |

`gen_crossline_groups.py` turns these into `crossline_groups.yaml` (one group per architecture,
runs = every measurement across lines), which `SI/topology_tables/gen_rep_groups.py` then merges
with the HEK bio-replicate groups for the SI tables.

## Split semantics (SSOT)

`partial = Y + cascades` is the only line-B data the adapt/joint levels train on;
`remaining = all − partial` (`!NetworkSetDifference`) is everything else, predicted as
held-out. Editing `*_partial.yaml` automatically updates `remaining`. The partial
composition is **manual for now** (3 `_Y` singles + 2 cascades — a deliberately small,
architecturally-mixed few-shot set); later we can search for the best minimal set by
editing only the partial file.

## Caveats

- Validate any selector against the live DB with
  `biocomp-check --dataset paper-jobs/data/cell_types/<file>.yaml`.
- `weight` set on a `!NetworkSetUnion` / `Difference` / `Intersection` now overrides all
  members (fixed 2026-06-03; previously silently ignored on set *operations*). The
  training jobs use this to upweight the few non-HEK circuits.
