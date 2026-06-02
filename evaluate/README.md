# `paper-jobs/evaluate/`

Quantitative experiments whose data rooms / sweeps are bulky enough to live
outside `figures/`. Most per-figure validation jobs (e.g. measured-vs-predicted
for Fig 5, design validation for Fig 6) live under `figures/fig{N}/`.

## What's here

- `scaling/` — PgU matrix sampling scaling study (random vs handpicked
  subsets, k = 1..64 → full 9×9 prediction). **This is Fig 3 panel d**
  (`scripts/plot_scaling.py`); it lives here because of its model/data room
  (360+ training runs). Own README + scripts.
- `diagnostics/` — ad-hoc diagnostic outputs (gitignored).
