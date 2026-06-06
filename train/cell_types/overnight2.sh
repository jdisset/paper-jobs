#!/usr/bin/env bash
# Arm 2 of the overnight campaign: warm-start transfer off the BETTER non-KL base (hek_base_ctx,
# the released-generalization backbone) instead of the under-trained from-scratch KL base. The
# context-KL loss is on regardless (wired into the loss), so the new CHO row is still regularized
# during adaptation -> best backbone + stable few-shot. This tests whether the strongest config
# (non-KL base + few-shot CHO, plain and enriched) beats the non-KL base zero-shot (0.0309) on
# the held-out CHO circuits, especially the complex ones where CHO diverges from HEK.
#
# Auto-waits for the main campaign's overnight.DONE before starting (no GPU contention). Launch:
#   paper-jobs/deploy/roy run --no-tty -- 'setsid bash paper-jobs/train/cell_types/overnight2.sh \
#     >/home/jean/bc_training_runs/cell_types/overnight2.log 2>&1 </dev/null & echo LAUNCHED $!'
set -uo pipefail
export BASE=${BASE:-/home/jean/bc_training_runs/cell_types}
J=paper-jobs/train/cell_types
LR=0.005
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

evalset() {
  local set=$1; shift
  say "EVAL $set : $*"
  DEVICE=gpu bash "$J/eval_on.sh" "$set" "$@" 2>&1
}

evalpk() {  # $1 set-dir  $2 label  $3 pickle  (zero-shot reference of an explicit pickle)
  local set=$1 lab=$2 pk=$3; local E="$BASE/eval_$set"; rm -rf "$E/$lab"
  say "EVAL-REF $set/$lab"
  biocomp-eval --model-paths "$pk" --eval-datasets "paper-jobs/data/cell_types/$set" \
    -o "$E/$lab" --stats-only --skip-plots --device gpu 2>&1
}

say "ARM2 waiting for main campaign (overnight.DONE)..."
while [ ! -f "$BASE/overnight.DONE" ]; do sleep 120; done
say "===== ARM2 (transfer off non-KL base) START ====="
rm -f "$BASE/overnight2.DONE"

# non-KL base zero-shot on the 9-circuit enriched held-out (matched M3 for the enriched arm;
# base_nonkl on remaining_cho already exists from the main campaign's Cref stage)
evalpk remaining_cho_bp base_nonkl "$NONKLBASE"

# CHO transfer off the non-KL base (plain partial)
say "### A1 CHO transfer off non-KL base"
for S in "${SEEDS[@]}"; do
  train "transfer_hek_cho_nonkl_s$S" +"$J/transfer.yaml" ++line=cho ++seed="$S" \
    ++peak_learning_rate="$LR" ++init_from="$NONKLBASE"
done
evalset remaining_cho $(seedn transfer_hek_cho_nonkl)

# CHO enriched transfer off the non-KL base (+1 complex bandpass in the partial)
say "### A2 CHO enriched transfer off non-KL base"
for S in "${SEEDS[@]}"; do
  train "transfer_hek_cho_bp_nonkl_s$S" +"$J/transfer.yaml" ++line=cho ++seed="$S" \
    ++peak_learning_rate="$LR" ++partial_set=cho_partial_bp ++init_from="$NONKLBASE"
done
evalset remaining_cho_bp $(seedn transfer_hek_cho_bp_nonkl) $(seedn transfer_hek_cho_nonkl)

# A3: the line_weight test. The partial is weighted only 0.15 vs the full HEK corpus, so the few
# CHO circuits (incl. the 1 complex exemplar) are ~0.16% of the gradient — too weak to reshape the
# backbone for complex CHO. Upweight to 8 (the 6 CHO circuits now ~8% of sampling) and re-run the
# enriched arm off the non-KL base. If THIS rescues the held-out complex circuits, line_weight (not
# backbone or coverage) was the bottleneck; if not, few-shot complex cross-line transfer is just hard.
say "### A3 CHO enriched, high line_weight=8, off non-KL base"
for S in "${SEEDS[@]}"; do
  train "transfer_hek_cho_bp_nonkl_w8_s$S" +"$J/transfer.yaml" ++line=cho ++seed="$S" \
    ++peak_learning_rate="$LR" ++partial_set=cho_partial_bp ++init_from="$NONKLBASE" ++line_weight=8
done
evalset remaining_cho_bp $(seedn transfer_hek_cho_bp_nonkl_w8)

say "===== ARM2 DONE ====="
touch "$BASE/overnight2.DONE"
