#!/usr/bin/env bash
# HEK->HEK batch control: eval the released non-KL base (hek_base_ctx, the cell-line study's
# best zero-shot model) on architecture-matched HEK batch pairs. Each pair has one batch IN the
# training corpus (in-distribution reference) and a twin batch HELD OUT (same circuits, separate
# experiment). The held-out eRMSE = pure between-experiment (batch) variance, same cell line --
# the HEK analog of the HEK->CHO/ARPE cell-line eRMSE. Parse with parse_eval.py.
#
#   paper-jobs/deploy/roy run -- bash paper-jobs/train/cell_types/hek_batch_control.sh
set -uo pipefail
BASE=${BASE:-/home/jean/bc_training_runs/cell_types}
DEVICE=${DEVICE:-gpu}
PK=paper-jobs/models/cell_types/hek_base_ctx.bestmodel.pickle   # non-KL released base

run() {  # $1 = selector dir under data/cell_types/
  local set=$1 out="$BASE/eval_$1/base"
  echo ">>> eval $set ($DEVICE): $PK"
  rm -rf "$out"
  biocomp-eval --model-paths "$PK" --eval-datasets "paper-jobs/data/cell_types/$set" \
    -o "$out" --stats-only --skip-plots --device "$DEVICE"
}

# NoiseFloor (1.5-yr gap) + uORF (10-day gap): each has one batch IN corpus + a held-out twin.
# GRANT (6-week 2026 bandpass): neither batch in corpus, so it is a natural experiment instead --
# the model nails batch A (on-model, eRMSE ~0) and deviates on batch B, isolating the batch effect.
for s in hek_batch_nf_incorpus hek_batch_nf_heldout hek_batch_uorf_incorpus hek_batch_uorf_heldout \
         hek_batch_grant_a hek_batch_grant_b; do
  run "$s"
done
echo "hek_batch_control DONE"
