# Cell-type transfer ladder (HEK → ARPE-19 / CHO)

Demonstrates that the BMN extrapolates across cell types: it learns a per-cell-type
embedding and transfers a HEK-trained backbone to under-represented lines. Full plan:
`paper-jobs/special_study/cell_type_transfer/PLAN.md`.

The ladder isolates *where* the adaptation capacity comes from by progressively
unfreezing:

| rung | backbone | trains | question |
|---|---|---|---|
| 0 | HEK (`SMLcLblLbrN`) | nothing | zero-shot: how wrong is HEK applied to a new line? |
| **1** | HEK base, **frozen** | cell_type codebook only | can a per-cell-type embedding *alone* adapt? |
| 2 | HEK+CHO joint, then frozen | embedding for the held-out line | does one cross-line contrast make the embedding a usable knob? |
| 3 | everything | backbone + embeddings jointly | full-capacity ceiling |

The headline is the **rung-1 → rung-2 delta** (the user's hypothesis): training the
backbone on even one cross-cell-type contrast makes the `cell_type` embedding a
meaningful adaptation axis that is degenerate when the backbone has only ever seen HEK.

## Rung 1 (this dir: `start.yaml`)

```bash
# from a synced roy (paper-jobs/deploy/roy sync):
paper-jobs/deploy/roy run --no-tty -- \
  biocomp-train +paper-jobs/train/cell_types/start.yaml ++seed=1 \
  --base-dir=/home/jean/bc_training_runs/cell_types
```

- **Warm-start:** `hek_base_ctx.bestmodel.pickle` (the published HEK model retrofitted
  context-active; predictions byte-identical on HEK). The warm-start grows the codebook
  from `{HEK293FT}` to `{HEK293FT, ARPE19, CHO}` by value.
- **Embed-only:** `train_context_only: true` freezes every shared backbone param, so the
  2×|cell_types| codebook is the only trainable tensor (a `!set_default` knob in
  `training_configs/base.yaml`, default off).
- **Data:** `data/cell_types/seeds_both.yaml` (6 ARPE-19 + 6 CHO single-ERN seeds). No
  HEK data, so the HEK embedding row stays at its reference.
- **Output:** `…/cell_types/<DATE>-rung1_embed_hek-NNN/` with `train_context_only` and
  `context_values` recorded in the model metadata.

## Evaluate

Predict the held-out complex circuits and compare against rung 0:

```bash
paper-jobs/deploy/roy run --no-tty -- \
  biocomp-eval --model-paths '<run>/training/replicates/rep_*.model.pickle' \
  --eval-datasets paper-jobs/data/cell_types/heldout_both.yaml \
  -o /home/jean/bc_training_runs/cell_types/eval --stats-only --device gpu
```

Embeddings land in `shared/context/cell_type/codebook_means` — directly plottable in 2D
(why we chose `embedding_dim=2`).

## Gotcha: warm-start architecture must match the backbone

Warm-start overlays the pretrained shared params onto **this job's** compute config, so
every architecture knob must match what the backbone was trained with, or you get a
shape error (e.g. `Values to quantize shape (1,1) does not match embedding values shape
(9,2)`). `SMLcLblLbrN`/`hek_base_ctx` were trained with `rate_dim=2`, so `start.yaml`
forces `!define rate_dim: 2` even though `training_configs/base.yaml` defaults to 1.
