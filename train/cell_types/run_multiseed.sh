#!/usr/bin/env bash
# Multi-seed joint@LR for BOTH permutations -> error bars on the few-shot transfer result
# (the single-seed CHO->ARPE19 -17% win did NOT replicate as ARPE19->CHO; this measures the
# spread). joint warm-starts hek_base_ctx directly (no separate backbone), so each seed is one
# self-contained training. Evals every run on `remaining`; aggregate held-out-B across seeds with
# biocomp-devbook/claude/tmp/aggregate_multiseed.py.
#
#   paper-jobs/deploy/roy run --no-tty -- bash paper-jobs/train/cell_types/run_multiseed.sh [LR] [SEED...]
#     default: LR=0.005, seeds 1 2 3 4 5

BASE=${BASE:-/home/jean/bc_training_runs/cell_types}
LR=${1:-0.005}; shift 2>/dev/null || true
SEEDS="${*:-1 2 3 4 5}"
J=paper-jobs/train/cell_types
tag="lr${LR/./p}"

names=()
for LA in cho arpe19; do
  LB=$([ "$LA" = cho ] && echo arpe19 || echo cho)
  for S in $SEEDS; do
    rn="joint_${LA}_${LB}_${tag}_s${S}"
    echo "######## joint $LA->$LB seed $S ########"
    if biocomp-train +"$J/joint.yaml" ++line_a="$LA" ++seed="$S" ++peak_learning_rate="$LR" ++runname="$rn" --base-dir="$BASE"; then
      names+=("$rn")
    else
      echo "######## $rn FAILED ########"
    fi
  done
done

echo "######## training done; evaluating ${#names[@]} runs ########"
DEVICE=gpu bash "$J/eval_on.sh" remaining "${names[@]}"
echo "######## multiseed complete (LR=$LR) ########"
