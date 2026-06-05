#!/usr/bin/env bash
# 3-way transfer-learning comparison for ONE held-out line (default ARPE-19): does HEK
# pretraining transfer to a few-shot new cell line? For each seed, train M1 (scratch =
# partial only, no HEK) and M2 (transfer = HEK + partial), then score both + M3 (the HEK
# base, HEK only / zero-shot) on the 10 held-out remaining-<line> circuits. M2 < {M1, M3}
# is the transfer-learning win.
#
#   paper-jobs/deploy/roy run --no-tty -- bash paper-jobs/train/cell_types/run_transfer.sh [LINE] [SEEDS...]

export BASE=${BASE:-/home/jean/bc_training_runs/cell_types}
J=paper-jobs/train/cell_types
LR=${LR:-0.005}                       # the LR the cell-type sweep found best
lrt="lr${LR//./p}${TAG:+_$TAG}"       # optional TAG (e.g. kl) to A/B against earlier runs
LINE=${1:-arpe19}; shift || true
[ $# -eq 0 ] && set -- 1 2 3
SEEDS=("$@")

names=()
for S in "${SEEDS[@]}"; do
  m1="scratch_${LINE}_partial_${lrt}_s${S}"; m2="transfer_hek_${LINE}_${lrt}_s${S}"
  biocomp-train +"$J/scratch.yaml"  ++line="$LINE" ++seed="$S" ++peak_learning_rate="$LR" ++runname="$m1" --base-dir="$BASE"
  biocomp-train +"$J/transfer.yaml" ++line="$LINE" ++seed="$S" ++peak_learning_rate="$LR" ++runname="$m2" --base-dir="$BASE"
  names+=("$m1" "$m2")
done
DEVICE=gpu bash "$J/eval_on.sh" "remaining_${LINE}" --base "${names[@]}"
echo "transfer comparison DONE (line=$LINE lr=$LR seeds=${SEEDS[*]})"
