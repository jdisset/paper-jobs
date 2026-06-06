#!/usr/bin/env bash
# Arm 3: freeze-backbone embed-only adaptation (the SSOT embed.yaml level). A1 showed full-backbone
# fine-tuning off the non-KL base HURTS (0.0416 vs non-KL zero-shot 0.0309) — few-shot
# re-optimization "forgets" the better backbone. So FREEZE the non-KL backbone and train ONLY the
# new CHO 2-D embedding row on CHO's partial (no HEK in the batch, so the row gets full gradient).
# This keeps the 0.0309 backbone intact and just learns where CHO sits. Two partials: the simple
# 5-circuit one and the enriched (+1 complex). If embed beats non-KL zero-shot (esp. complex),
# freezing is the recipe for few-shot cell-line adaptation. Launch when GPU is free:
#   paper-jobs/deploy/roy run --no-tty -- 'setsid bash paper-jobs/train/cell_types/overnight3.sh \
#     >/home/jean/bc_training_runs/cell_types/overnight3.log 2>&1 </dev/null & echo LAUNCHED $!'
set -uo pipefail
export BASE=${BASE:-/home/jean/bc_training_runs/cell_types}
J=paper-jobs/train/cell_types
RUNS="$BASE/cell_types"
SEEDS=(1 2 3 4)
NONKLBASE=paper-jobs/models/cell_types/hek_base_ctx.bestmodel.pickle

ts() { date +%H:%M:%S; }
say() { echo "[$(ts)] $*"; }
have() { ls -t "$RUNS"/*-"$1"-*/training/*.bestmodel.pickle >/dev/null 2>&1; }
seedn() { for s in "${SEEDS[@]}"; do printf '%s ' "${1}_s${s}"; done; }

train() {
  local name=$1; shift
  if have "$name"; then say "SKIP $name (exists)"; return 0; fi
  say "TRAIN START $name"; local t0=$SECONDS
  biocomp-train "$@" ++runname="$name" --base-dir="$BASE" \
    && say "TRAIN END   $name  ($((SECONDS-t0))s)" || say "TRAIN FAIL  $name  ($((SECONDS-t0))s)"
}

evalset() { local set=$1; shift; say "EVAL $set : $*"; DEVICE=gpu bash "$J/eval_on.sh" "$set" "$@" 2>&1; }

say "===== ARM3 (freeze-backbone embed-only off non-KL base) START ====="
rm -f "$BASE/overnight3.DONE"

# embed CHO row, simple partial, frozen non-KL backbone  (line_a=arpe19 -> line_b=cho)
say "### embed CHO (simple partial) off non-KL base"
for S in "${SEEDS[@]}"; do
  train "embed_cho_nonkl_s$S" +"$J/embed.yaml" ++line_a=arpe19 ++init_from="$NONKLBASE" ++seed="$S"
done
evalset remaining_cho $(seedn embed_cho_nonkl)

# embed CHO row, enriched partial (+1 complex), frozen non-KL backbone
say "### embed CHO (enriched partial) off non-KL base"
for S in "${SEEDS[@]}"; do
  train "embed_cho_bp_nonkl_s$S" +"$J/embed.yaml" ++line_a=arpe19 ++init_from="$NONKLBASE" \
    ++partial_set=cho_partial_bp ++seed="$S"
done
evalset remaining_cho_bp $(seedn embed_cho_bp_nonkl)

# Contrast: full fine-tuning (backbone NOT frozen) with a STRONG CHO signal (line_weight=8) off the
# non-KL base. If this still regresses to ~0.042 like A1 (weight 0.15), it confirms that the lever
# is FREEZING the backbone, not the amount of CHO signal — full FT forgets the good backbone at any
# weight. (This is the line_weight test, now framed as the freeze-vs-finetune contrast.)
say "### full-FT enriched, line_weight=8, off non-KL base (freeze-vs-finetune contrast)"
for S in "${SEEDS[@]}"; do
  train "transfer_hek_cho_bp_nonkl_w8_s$S" +"$J/transfer.yaml" ++line=cho ++seed="$S" \
    ++peak_learning_rate=0.005 ++partial_set=cho_partial_bp ++init_from="$NONKLBASE" ++line_weight=8
done
evalset remaining_cho_bp $(seedn transfer_hek_cho_bp_nonkl_w8)

say "===== ARM3 DONE ====="
touch "$BASE/overnight3.DONE"
