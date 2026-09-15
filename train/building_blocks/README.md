# Building-blocks model (Fig 3c)

The counterpart to `train/promoters/`: where that one trains on **everything** and gives Fig
5a, this trains on **only the elementary circuits** and gives Fig 3c. Nothing multi-ERN,
nothing multi-layer, nothing composed. Same `!InnerNodesPanel`, same trajectories, different
evidence — so the pair answers "what do the shared modules look like when fit from the
simplest measurements alone?"

## Training set (274 networks, HEK293FT)

| group | what | networks | selector |
|---|---|---|---|
| matrices | single ERN x all 9x9 uORF combinations, 3 ERNs, +-uORFs | 243 | `data/basic_sets/1_Single_Matrix-*` |
| uORFs with marker | 1:1 {mMaroon1 marker, Nx uORF -> mNeonGreen} | 18 | `data/basic_sets/11_L1_uORFs.yaml` |
| promoters with marker | 3 reporter pairs + `All_Promoters` | 10 | `data/promoters/marker_pairs.yaml` |
| single ERN with promoters | `hPGK_CasE_1_1` / `UbC_Csy4_1_1` / `CAG_Pgu_1_1` | 3 | `data/promoters/single_ern.yaml` |

The last two are new selectors, both thin layers over `data/promoters/_arm.yaml`, which grew
a `lines` knob for this job (default is still all three lines, so every existing consumer —
`heldin` 39, `heldout` 6, `common_multiprom` 15 — is byte-identical).

**HEK only.** The matrices and the uORF titration are HEK anyway, so taking `lines: [H]`
keeps the whole set single-line and the `cell_type` code book ends up with one row
(`Context embedding 'cell_type': 1 values ['HEK293FT']`) — the same context-free regime as
`train/generalization`. `++lines='[H, A, C]'` pulls in ARPE-19 / CHO (39 promoter networks
instead of 13) and populates the cell-line book, at the cost of mixing a second axis into a
figure that is about mechanism.

## Why the two code books are the point

This is the smallest training set that still constrains **both** learned weight knobs:

- `tl_rate` (9 uORFs) — from the matrices (all 81 combinations) *and* the titration series.
- `tc_rate` (4 promoters) — from 13 networks, and from nothing else in the set. The matrices
  are all hEF1a, so they do not compete for those rows; they just dilute the gradient.

13 of 274 (4.7 %) is the same regime as `train/promoters`, where 45 of 624 (7.2 %) trained a
good 4-row book. If the promoter rows come out under-trained, `++promoter_weight=5.0`.

## Weights

Every network is **1.0** — one measurement, one vote. The basic sets carry their own
`dataweight_*` defaults, but those are legacy hand-tuned values spanning ~4 orders of
magnitude (`1_Single_Matrix-CasE_uORFs` 0.000829 vs `11_L1_uORFs` 4.76), and the
generalization sweep overrides all of them with class-normalized weights. `weight` is a
**per-network multiplier on the loss**, not a sampling rate, so leaving the defaults in place
would have made 243 matrix networks contribute less in total than a handful of titration
ones. Knobs: `++uorf_weight`, `++promoter_weight`.

## Run

```bash
paper-jobs/deploy/roy sync
paper-jobs/deploy/roy run -- broodmon +paper-jobs/train/building_blocks/run.yaml
```

Output: `$BIOCOMP_ROOT/Training/raw/building_blocks/**building_blocks**/<DATE>-hek-000/`
(the doubled segment is real — `biocomp-train` nests under `--base-dir` by
`experiment_name`; the resume check is aimed at the nested dir, see
`train/promoters/README.md` for the same trap). Resume-aware: archive the run dir to force a
fresh one.

`params_interval: 2` is set, so the run stores ~170 parameter snapshots (~0.2 GB) and both
code books get an init -> final trajectory. See `train/promoters/README.md` for why that knob
was unreachable before 2026-08-26 and why `opt_state` / `apply_aux` must be excluded from it.

## Then plot (Fig 3c)

Same panel as Fig 5a, different model:

```bash
jeanplot +paper-jobs/figures/fig3/innernodes.yaml
```

which is a thin layer over `figures/fig5/innernodes.yaml` pinned to this model and this run's
history. `figures/fig3/README.md` panel **c**.

## Result (2026-08-27)

Trained on roy in **8m47s** (274 networks, 2 replicates, best-of-2 released as
`paper-jobs/models/building_blocks/hek.bestmodel.pickle`,
`blockeredithat-asianishingho-unacherism`). Training loss **0.00073** — much lower than the
trained-on-everything model's 0.0039, as expected: this set is narrow and internally
consistent, so the number says "easy fit", not "better model".

Both code books came out populated and plottable, with 170-point trajectories each:

| book | rows | trajectory |
|---|---|---|
| `tl_rate` (uORFs) | 9 | yes |
| `tc_rate` (promoters) | 4 | yes |
| `cell_type` | 1 (HEK293FT) | degenerate by design |

### The uORF book is the strong half; the promoter book is thin

Promoter strength (same probe as `train/promoters`, `biocomp-devbook/claude/promoter_strength.py`):

| model | hEF1a | CAG | hPGK | UbC | span |
|---|---|---|---|---|---|
| building blocks (this) | 1.00 | **1.00** | 0.63 | 0.53 | 1.91x |
| trained on everything (`models/promoters/full`) | 1.00 | **1.18** | 0.63 | 0.44 | 2.66x |

**hPGK agrees exactly (0.63)** — a genuine cross-check, since the two models share almost no
promoter data beyond the HEK arm. But **CAG collapses onto hEF1a here**, which the
trained-on-everything model and the model-free `figures/fig1/promoter_sweep.yaml` both
contradict (CAG is the strongest promoter).

That is a data limit, not a bug. HEK-only leaves **7 `tc_rate` edges per new promoter**
(19 for hEF1a) against 30 in the three-line panel. The embedding still *separates* CAG —
it sits at (0.22, 3.45) with hEF1a at (0.07, -0.03) — so the code book has moved it; the
induced transcription curve just has not been pinned to a different level. Under-determined,
in other words, exactly where the evidence is thinnest.

**If the promoter half of Fig 3c needs to stand on its own**, re-run with more promoter
evidence and re-plot (8-9 min):

```bash
# 3x the promoter data (39 networks instead of 13); adds a 3-row cell_type book
broodmon +paper-jobs/train/building_blocks/run.yaml ++lines='[H, A, C]' ++runname=allines
# or keep it single-line and just weight the promoter blocks up
broodmon +paper-jobs/train/building_blocks/run.yaml ++promoter_weight=5.0 ++runname=pw5
```

The uORF half needs no such caveat: 9 rows fit from 243 matrix networks covering all 81
combinations plus an 18-point titration series is the best-constrained weight book in the
project.
