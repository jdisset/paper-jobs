#!/usr/bin/env bash
# Overnight cell-type transfer campaign. Sequential (one RTX 5090 = one train at a time),
# idempotent (skips a run whose .bestmodel.pickle already exists), self-logging with per-stage
# timing. Launch DETACHED so an ssh drop can't kill it:
#
#   paper-jobs/deploy/roy run --no-tty -- 'setsid bash paper-jobs/train/cell_types/overnight.sh \
#     >/home/jean/bc_training_runs/cell_types/overnight.log 2>&1 </dev/null & echo LAUNCHED $!'
#
# Poll:  tail -f .../overnight.log ;  done sentinel: .../overnight.DONE
#
# The question: does HEK pretraining transfer to a NEW cell line few-shot, and is a divergent
# line (CHO) more transfer-friendly than a HEK-like one (ARPE-19)? n=4 seeds everywhere so the
# error bars aren't lost in seed noise. Zero-shot = predict-as-HEK (the base has no new-line row).
#   Cref  base zero-shot refs   KL base + non-KL base on remaining_{cho,arpe19}
#   C1    CHO 3-way             scratch_cho / transfer_hek_cho            -> eval remaining_cho
#   C4    ARPE 3-way (top-up)   scratch/transfer to s4                    -> eval remaining_arpe19
#   C3    CHO enriched partial  transfer on cho_partial_bp (+1 complex)   -> eval remaining_cho_bp
#   C2    ARPE enriched partial transfer on arpe19_partial_bp(+1 complex) -> eval remaining_arpe19_bp
#   C0    base seeds            hek_base_ctx_kl s2..4 (M3 error bars)     -> eval remaining_{arpe19,cho}
set -uo pipefail
export BASE=${BASE:-/home/jean/bc_training_runs/cell_types}
J=paper-jobs/train/cell_types
LR=0.005
RUNS="$BASE/cell_types"
SEEDS=(1 2 3 4)        # n=4 so error bars aren't lost in seed noise

KLBASE=paper-jobs/models/cell_types/hek_base_ctx_kl.bestmodel.pickle
NONKLBASE=paper-jobs/models/cell_types/hek_base_ctx.bestmodel.pickle

ts() { date +%H:%M:%S; }
say() { echo "[$(ts)] $*"; }
have() { ls -t "$RUNS"/*-"$1"-*/training/*.bestmodel.pickle >/dev/null 2>&1; }
seedn() { for s in "${SEEDS[@]}"; do printf '%s ' "${1}_s${s}"; done; }   # "pre" -> pre_s1 pre_s2 ...

evalpk() {  # $1 set-dir  $2 label  $3 pickle  (zero-shot reference eval of an explicit pickle)
  local set=$1 lab=$2 pk=$3
  say "EVAL-REF $set/$lab : $pk"
  local E="$BASE/eval_$set"; rm -rf "$E/$lab"
  biocomp-eval --model-paths "$pk" --eval-datasets "paper-jobs/data/cell_types/$set" \
    -o "$E/$lab" --stats-only --skip-plots --device gpu 2>&1
}

train() {  # $1 runname  $2... extra biocomp-train args (the +job and ++overrides)
  local name=$1; shift
  if have "$name"; then say "SKIP $name (exists)"; return 0; fi
  say "TRAIN START $name"
  local t0=$SECONDS
  biocomp-train "$@" ++runname="$name" --base-dir="$BASE" \
    && say "TRAIN END   $name  ($((SECONDS-t0))s)" \
    || say "TRAIN FAIL  $name  ($((SECONDS-t0))s)"
}

evalset() {  # $1 set-dir  $2... model run-names (prefix with __base__ to add the released base)
  local set=$1; shift
  local args=()
  for m in "$@"; do [ "$m" = __base__ ] && args+=(--base) || args+=("$m"); done
  say "EVAL $set : $*"
  DEVICE=gpu bash "$J/eval_on.sh" "$set" "${args[@]}" 2>&1
}

say "===== OVERNIGHT CAMPAIGN START (LR=$LR, n=${#SEEDS[@]}) ====="
rm -f "$BASE/overnight.DONE"

# ---- Cref: base zero-shot references (both bases, both lines) ----------------
# Is CHO divergent enough that HEK zero-shot fails (transfer NEEDED), while ARPE-19 is HEK-like
# (zero-shot already suffices)? KL base = what transfer warm-starts from (base-matched M3);
# non-KL base = the stronger-but-unregularized reference (it zero-shots ARPE-19 at ~0.027).
say "### Cref base zero-shot references"
for SET in remaining_cho remaining_arpe19; do
  evalpk "$SET" base_kl    "$KLBASE"
  evalpk "$SET" base_nonkl "$NONKLBASE"
done

# ---- C1: CHO 3-way (the decisive divergent-line test) -----------------------
say "### C1 CHO 3-way"
for S in "${SEEDS[@]}"; do
  train "scratch_cho_partial_klbase_s$S"  +"$J/scratch.yaml"  ++line=cho ++seed="$S" ++peak_learning_rate="$LR"
  train "transfer_hek_cho_klbase_s$S"     +"$J/transfer.yaml" ++line=cho ++seed="$S" ++peak_learning_rate="$LR"
done
evalset remaining_cho __base__ $(seedn scratch_cho_partial_klbase) $(seedn transfer_hek_cho_klbase)

# ---- C4: ARPE-19 3-way headline (top existing s1-3 up to n=4) ---------------
say "### C4 ARPE-19 3-way headline"
for S in "${SEEDS[@]}"; do
  train "scratch_arpe19_partial_lr0p005_klbase_s$S" +"$J/scratch.yaml"  ++line=arpe19 ++seed="$S" ++peak_learning_rate="$LR"
  train "transfer_hek_arpe19_lr0p005_klbase_s$S"    +"$J/transfer.yaml" ++line=arpe19 ++seed="$S" ++peak_learning_rate="$LR"
done
evalset remaining_arpe19 __base__ $(seedn scratch_arpe19_partial_lr0p005_klbase) $(seedn transfer_hek_arpe19_lr0p005_klbase)

# ---- C3: CHO enriched partial (+1 complex bandpass) -------------------------
say "### C3 CHO enriched partial"
for S in "${SEEDS[@]}"; do
  train "transfer_hek_cho_bp_klbase_s$S" +"$J/transfer.yaml" ++line=cho ++seed="$S" \
    ++peak_learning_rate="$LR" ++partial_set=cho_partial_bp
done
evalset remaining_cho_bp __base__ $(seedn transfer_hek_cho_bp_klbase) $(seedn transfer_hek_cho_klbase)

# ---- C2: ARPE-19 enriched partial (+1 complex bandpass) ---------------------
say "### C2 ARPE-19 enriched partial"
for S in "${SEEDS[@]}"; do
  train "transfer_hek_arpe19_bp_klbase_s$S" +"$J/transfer.yaml" ++line=arpe19 ++seed="$S" \
    ++peak_learning_rate="$LR" ++partial_set=arpe19_partial_bp
done
evalset remaining_arpe19_bp __base__ $(seedn transfer_hek_arpe19_bp_klbase) $(seedn transfer_hek_arpe19_lr0p005_klbase)

# ---- C0: extra base seeds for M3 (zero-shot) error bars ---------------------
say "### C0 base seeds for M3 error bars"
for S in 2 3 4; do
  train "hek_base_ctx_kl_s$S" +"$J/base.yaml" ++seed="$S"
done
evalset remaining_arpe19 hek_base_ctx_kl_s2 hek_base_ctx_kl_s3 hek_base_ctx_kl_s4
evalset remaining_cho     hek_base_ctx_kl_s2 hek_base_ctx_kl_s3 hek_base_ctx_kl_s4

say "===== OVERNIGHT CAMPAIGN DONE ====="
touch "$BASE/overnight.DONE"
