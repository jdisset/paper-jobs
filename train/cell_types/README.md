# Cell-type transfer (HEK → ARPE-19 / CHO)

Demonstrates that the BMN extrapolates across cell types: it learns a per-cell-type
embedding and transfers a HEK-trained backbone to under-represented lines.

**A / B are a permutation of (CHO, ARPE-19):** A is the "fully seen" non-HEK line; B is
the held-out line we only see a 5-circuit `partial` of. Run both directions
(`++line_a=cho` → B=ARPE-19, and `++line_a=arpe19` → B=CHO) for a symmetry check. The
headline is always **remaining-B** (the 10 line-B circuits never trained on).

## The 3 levels

| level | job | trains on | trainable | question |
|---|---|---|---|---|
| 1 zero-shot | *(eval only)* | — | nothing | how wrong is the HEK base on a new line, out of the box? |
| 2 embed | `backbone.yaml` → `embed.yaml` | backbone: HEK + **full A**; then **partial B** | backbone: all; embed: **codebook only** | does one cross-line contrast (A) make B's embedding a usable adaptation knob? |
| 3 joint | `joint.yaml` | HEK + full A + **partial B** | all | does letting the backbone (not just the embedding) see partial-B beat embed-only? |

Why we dropped the old "embed on a HEK-only backbone": tuning an embedding in a space
that contains a single point (HEK) is degenerate — there is no contrast to define a
direction. Level 2 always trains the backbone on a real HEK↔A contrast first.

`partial B` = 3 `_Y` singles + 2 cascades (`data/cell_types/{line}_partial.yaml`).
`remaining B` = the other 10 circuits (`{line}_remaining.yaml`). All non-HEK lines are
upweighted (`line_a_weight`, `line_b_weight`, default 0.15) so their few circuits survive
the ~569 HEK ones.

## Run (on a synced roy — `paper-jobs/deploy/roy sync`)

```bash
B=/home/jean/bc_training_runs/cell_types

# Level 1 — zero-shot baseline (no training): predict both lines' remaining sets with the HEK base
paper-jobs/deploy/roy run --no-tty -- \
  biocomp-eval --model-paths paper-jobs/models/cell_types/hek_base_ctx.bestmodel.pickle \
  --eval-datasets paper-jobs/data/cell_types/remaining -o $B/eval/zero_shot --stats-only --device gpu

# Level 2a — backbone (pick line_a; runname encodes it)
paper-jobs/deploy/roy run --no-tty -- \
  biocomp-train +paper-jobs/train/cell_types/backbone.yaml ++line_a=cho ++seed=1 --base-dir=$B

# Level 2b — embed-only adapt B on that frozen backbone (pass its .bestmodel.pickle)
paper-jobs/deploy/roy run --no-tty -- \
  biocomp-train +paper-jobs/train/cell_types/embed.yaml ++line_a=cho \
  ++init_from=$B/cell_types/<backbone_run>/training/<...>.bestmodel.pickle ++seed=1 --base-dir=$B

# Level 3 — joint
paper-jobs/deploy/roy run --no-tty -- \
  biocomp-train +paper-jobs/train/cell_types/joint.yaml ++line_a=cho ++seed=1 --base-dir=$B
```

Then swap `++line_a=arpe19` for the other permutation. Evaluate any trained model on the
held-out line with `biocomp-eval --eval-datasets paper-jobs/data/cell_types/remaining`
and rank by **eRMSE** (`ermse_latent`), not `ratio_rmse`.

## Files

- `_common.yaml` — shared plumbing (warm-start, `rate_dim=2`, loggers, metadata, budget
  defaults, `base_config` merge). No `training_set`: the three levels have structurally
  different sets, so each declares its own (no merge ambiguity).
- `backbone.yaml` / `embed.yaml` / `joint.yaml` — the three levels, each parameterized by
  `++line_a` (line_b is derived). `embed.yaml` requires `++init_from=<backbone pickle>`.

## Gotchas

- **Warm-start architecture must match.** Every level warm-starts the `SMLcLblLbrN` /
  `hek_base_ctx` family (`rate_dim=2`); `_common.yaml` forces `!define rate_dim: 2`. A
  mismatch is a quantization shape error, not a clean failure.
- **`embed` warm-starts a *backbone*, not the HEK base.** Pass the Level-2a output via
  `++init_from`. Preserving line A here took two fixes (both load-bearing):
  1. **Retain A's codebook row.** The warm-start grow target is `union(source_values,
     training_values)` (`union_context_values`), so the codebook becomes `{HEK, A, B}` and the
     stored `context_values` knows all three. Before this, the target was the training values
     only (B), so the grow silently *replaced* the codebook and **dropped A's row** — A's
     circuits then fell back to the default row at eval (a +230% eRMSE blowup that looked like
     "forgetting"). This lives in `biocomptools/run_training.py`.
  2. **Pin A's retained row.** `train_context_only` freezes the MLP backbone, then
     `make_codebook_freeze_hook` (`biocomp/context.py`) pins every codebook row not referenced
     by the training data to its warm-start value each step, so only B's row moves (otherwise
     decoupled AdamW weight decay would slowly drift A's data-less row toward the origin).
- **Codebook is the embedding.** Trained embeddings land in
  `shared/context/cell_type/codebook_means`, directly plottable in 2D (why `embedding_dim=2`).

## Drivers & diagnostics

- `run_sweep.sh` — full both-permutation sweep (L2 backbone→embed + L3 joint).
- `run_lr_sweep.sh [LINE_A] [LR ...]` — peak-LR sweep / commit of backbone+joint (embed
  dropped); evals each on `remaining`. The knee for joint is `peak_lr=0.005`.
- `eval_on.sh <set> [--base] NAME...` — SSOT eval driver: stats-only (`--skip-plots`) eval of
  named runs on any `data/cell_types/<set>/` dir, output to `eval_<set>/`. Use `remaining` for
  the held-out lines; `hek --base ...` for the **HEK-regression check** (base vs backbone/joint
  on the HEK corpus — confirms adding a line doesn't degrade HEK: it improves it, −35%).
- `rerun_embed.sh [LINE_A] [BACKBONE_SUBSTR] [TAG]` — re-run embed-only with the row-freeze
  fix, warm-starting a named backbone, then eval `remaining`.
