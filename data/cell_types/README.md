# Cell-type data selectors (ARPE-19 / CHO)

`!NetworkSet` selectors for the 2026-05-25 cross-cell-type experiments. These are
the canonical SSOT for the cell-type generalization / transfer study (the plotting
copies under `special_study/arpe19_cho/datasets/` predate this dir and select the
same rows; prefer these for training/eval/analysis).

All data are HEK-architecture-matched: every circuit here shares a recipe
`display_name` with a HEK experiment, so each ARPE-19/CHO circuit has a HEK twin.

## Files

| File | Rows | Content |
|------|------|---------|
| `atoms/arpe19_main.yaml` | 12 | `2026-05-25_ARPE19` panel (eBFP2/mKO2/mMaroon1 in, mNeonGreen out), final calib |
| `atoms/arpe19_Y.yaml` | 3 | `2026-05-25_ARPE19_Y` single-ERN circuits, **eYFP reporter** (different channel) |
| `atoms/cho_main.yaml` | 12 | `2026-05-25_CHO` panel, final calib |
| `atoms/cho_Y.yaml` | 3 | `2026-05-25_CHO_Y` single-ERN circuits, eYFP reporter |
| `arpe19_all.yaml` / `cho_all.yaml` | 15 | union(main, Y) |
| `arpe19_seed_singles.yaml` / `cho_seed_singles.yaml` | 3 | the single-ERN primitives (`*_out_1_1`) of the main panel — the few-shot "seed" |
| `arpe19_heldout_complex.yaml` / `cho_heldout_complex.yaml` | 9 | `main − seed_singles` (cascades, dual/triple-region, bandpass) — the held-out eval set |

The 12-circuit main panel per cell type: 3 single ERN (CasE/Csy4/PgU), 2 cascade,
2 dual-region, 1 triple-region, 4 bandpass. Same 12 architectures in ARPE-19 and CHO.

## Split semantics (SSOT)

`heldout_complex = (main) − (seed_singles)` via `!NetworkSetDifference`, so changing
the seed regex in `*_seed_singles.yaml` automatically updates the held-out complement.
The default seed is the 3 single-ERN circuits, mirroring the paper's existing
simple→complex generalization narrative.

## Caveats

- **No `cell_type` on the recipes.** These recipes carry no `cell_type` field, so a
  built network defaults to `HEK293FT` (see `biocomp/biocomp/context.py`). Using these
  as a genuine ARPE-19/CHO training signal requires injecting the cell line onto the
  networks — selectors alone don't do it. See the transfer study plan.
- **`_Y` reporter confound.** The `*_Y` sets use eYFP output, not the main panel's
  mNeonGreen. Keep them out of the core embedding-learning comparison; use as a
  supplementary seed/eval only.
- Validate any selector against the live DB with
  `biocomp-check --dataset paper-jobs/data/cell_types/<file>.yaml`.
