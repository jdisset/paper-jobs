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
| `mit_it.yaml` | — | — | Union of `mit_i.yaml` + `mit_t.yaml` (2D designs). Standalone DB selector; not currently consumed by a fig6 job (the validate jobs load parquet directly, see below) |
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
jeanplot +plot/jobs/dataset_prediction.yaml \
  ++model_path=models/designer.pickle \
  -d data/selected_designs/mit_i.yaml
```

The canonical Fig 6 validation renders do **not** consume these DB
selectors: `figures/fig6/validate_{i,t,m}.yaml` are DB-free and load the
calibrated parquet directly via `FileSource` (with the designer model and
the right input-axis convention). Run them with `jeanplot`:

```bash
jeanplot +figures/fig6/validate_i.yaml   # I (2D)
jeanplot +figures/fig6/validate_t.yaml   # T (2D)
jeanplot +figures/fig6/validate_m.yaml   # M (z-slice grid)
```

The selectors here are for the DB-backed path instead (the
`dataset_prediction` example above, training-set inclusion, bulk eval).

## Design-target maps (for the table's "Design target" column)

`grant2_m_targets.yaml` is a different kind of file: a `{recipe-stem: {path, name}}` map of the
inverse-design **target SVG** each circuit was optimised toward (not a NetworkSet selector). Pass
it to `dataset_table` via `--targets-file` to add a **Design target** column (the SVG target,
extruded over z to match the data cubes). `_no_targets.yaml` (`{}`) is the empty default. The
grant2_m mapping (bphigh→Bandpass+High, bplow→Bandpass+Low, lower_right→High+Low, M→MIT_M_sharp)
and how it was traced live in memory `project_grant2m_design_targets`.
