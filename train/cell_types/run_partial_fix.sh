#!/usr/bin/env bash
# Partial-set-fix experiment: does adding ONE complex bandpass (BPBLTRv1_7) to the CHO partial
# let the held-out complex CHO circuits transfer? Runs joint ARPE19->CHO with the enriched
# `cho_partial_bp` set, evals on `remaining`; compare the OTHER held-out complex circuits
# (BPBLTRv1_10, 3Rv1_1, BPv3_3, BPv5_1, DRBLTRv1_3) to baseline joint_arpe19_cho at the same seed.
#
#   paper-jobs/deploy/roy run --no-tty -- bash paper-jobs/train/cell_types/run_partial_fix.sh [SEED]

BASE=${BASE:-/home/jean/bc_training_runs/cell_types}
S=${1:-1}; LR=${LR:-0.005}
J=paper-jobs/train/cell_types
rn="joint_arpe19_cho_bp_s${S}"

biocomp-train +"$J/joint.yaml" ++line_a=arpe19 ++seed="$S" ++peak_learning_rate="$LR" \
  ++partial_set=cho_partial_bp ++runname="$rn" --base-dir="$BASE"
DEVICE=gpu bash "$J/eval_on.sh" remaining "$rn"
echo "partial_fix DONE ($rn)"
