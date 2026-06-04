#!/usr/bin/env bash
# Peak-LR sweep / commit for cell-type backbone+joint (embed dropped — it forgets line A).
# The 2026-06-03 diagnostic (CHO perm) found peak_lr=0.005 is the knee: joint beats the
# pristine L1 zero-shot on held-out ARPE-19 by -17% (vs +17% at the main sweep's 0.01). The
# backbone-retrain regression is ~+35% at EVERY LR (not an LR artifact) but is moot — joint
# wins absolutely. Retrains backbone+joint per LR with LR-tagged runnames, evals on `remaining`.
#
# Usage:  bash run_lr_sweep.sh [LINE_A] [LR ...]    (LINE_A default cho; LRs default the sweep)
#   diagnostic:  ... run_lr_sweep.sh                 # cho, {0.001,0.002,0.005}
#   commit:      ... run_lr_sweep.sh arpe19 0.005    # the other permutation at the knee

BASE=${BASE:-/home/jean/bc_training_runs/cell_types}
SEED=${SEED:-1}
LA=${1:-cho}; shift 2>/dev/null
LRS="${*:-0.001 0.002 0.005}"
LB=$([ "$LA" = cho ] && echo arpe19 || echo cho)
J=paper-jobs/train/cell_types

names=()
for LR in $LRS; do
  tag="lr${LR/./p}"   # 0.002 -> lr0p002
  echo "######## line_a=$LA peak_lr=$LR (tag=$tag) ########"
  ( set -e
    biocomp-train +"$J/backbone.yaml" ++line_a="$LA" ++seed="$SEED" ++peak_learning_rate="$LR" ++runname="backbone_hek_${LA}_$tag" --base-dir="$BASE"
    biocomp-train +"$J/joint.yaml"    ++line_a="$LA" ++seed="$SEED" ++peak_learning_rate="$LR" ++runname="joint_${LA}_${LB}_$tag"  --base-dir="$BASE"
  ) || { echo "######## $LA peak_lr=$LR FAILED ########"; continue; }
  names+=("backbone_hek_${LA}_$tag" "joint_${LA}_${LB}_$tag")
done

echo "######## training done; evaluating: ${names[*]} ########"
DEVICE=gpu bash "$J/eval_on.sh" remaining "${names[@]}"
echo "######## sweep complete (line_a=$LA) ########"
