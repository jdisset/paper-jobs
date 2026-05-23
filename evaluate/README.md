# `paper-jobs/evaluate/`

Quantitative experiments that aren't pinned to a single manuscript figure.
Per-figure validation jobs (e.g. measured-vs-predicted for Fig 5, design
validation for Fig 6) live under `figures/fig{N}/`.

## What's here

- `scaling/` — PgU matrix sampling scaling study (random vs handpicked
  subsets, k = 1..64 → full 9×9 prediction). Own README + scripts.
- `diagnostics/` — ad-hoc diagnostic outputs (gitignored).
