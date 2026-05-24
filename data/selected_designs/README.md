# `data/selected_designs/` — validation-data selectors for Fig 6

Each YAML here is a `NetworkSet` selector that picks out the experimental
validation data for one of the three selected Fig 6 designs (I, T, M)
from the biocomp database. They're the data-side counterpart to the
recipe artifacts in `design/selected_runs/mit_{i,t,m}/`.

| Selector | DB recipe | Experiment | Datafile |
|----------|-----------|------------|----------|
| `mit_i.yaml` | `2026-02-15_finaldesigns_I_1` | `2026-02-15_finaldesigns` | `Experiments/2026-02-15_finaldesigns/data/calibrated/finaldesigns_v1-YF5EKX7OBZ47Q/I_1.parquet` |
| `mit_t.yaml` | `2026-02-15_finaldesigns_T_1` | `2026-02-15_finaldesigns` | `Experiments/2026-02-15_finaldesigns/data/calibrated/finaldesigns_v1-YF5EKX7OBZ47Q/T_1.parquet` |
| `mit_m.yaml` | `2026-03-28_grant2_m_M_singlenode_export` | `2026-03-28_grant2_m` | `Experiments/2026-03-28_grant2_m/data/calibrated/final-YF5EKX7OBZ47Q/M_singlenode_export.parquet` |
| `mit_it.yaml` | — | — | Union of `mit_i.yaml` + `mit_t.yaml` (2D designs) — dataset used by `figures/fig6/validate_it.yaml` |
| `mit_all.yaml` | — | — | Union of all three (I + T + M) — useful for training / bulk inclusion |

## Recipe-equivalence verification

Each local selected-run recipe (`design/selected_runs/mit_{i,t,m}/*.yaml`) was
compared TU-by-TU against its DB counterpart using slot signatures
(insulator stripped) and per-CoTx ratios. All three matched:

- **I** and **T**: 100 % slot + ratio match on every TU. Plasmid-name
  differences (e.g. `L1_eBFP2` ↔ `L1.ST2-3_EBFP2`,
  `L1.ST1-2_CasE` ↔ `L1.ST1-2_1xCasE`) are cosmetic — both names
  resolve to identical part lists.
- **M**: all 7 ratios match exactly. 2 of the 7 TUs couldn't be resolved
  through the L1 parts library (plasmid `L1.ST1-2_1wPguR_mNG` isn't
  registered there), but the slot signatures of the unregistered
  DB plasmid match the local `tu_5` / `tu_7` slots and the ratios
  match to four decimal places — unambiguous match.

The sibling `design/selected_runs/mit_m/recipe.yaml` (slightly different
per-CoTx ratios) corresponds to DB recipe
`2026-03-28_grant2_m_M_singlenode_replay`. Swap the recipe name in
`mit_m.yaml` if you want that variant instead.

## Usage

```yaml
# Training set inclusion (weight knob auto-exposed):
<<: !NetworkSetUnion
  sets:
    - !include file:data/selected_designs/mit_i.yaml
    - !include file:data/selected_designs/mit_t.yaml
    - !include file:data/selected_designs/mit_m.yaml
```

Or as a plot-job dataset:

```bash
jeanplot +plot/entry/dataset_prediction.yaml \
  ++model_path=models/designer.pickle \
  -d data/selected_designs/mit_i.yaml
```

For the canonical Fig 6 validation render (with the designer model and
the right input-axis convention), use:

```bash
biocomp-plot +figures/fig6/validate_it.yaml   # I and T (2D combined_pred)
biocomp-plot +figures/fig6/validate_m.yaml    # M (3×3 z-slice grid)
```
