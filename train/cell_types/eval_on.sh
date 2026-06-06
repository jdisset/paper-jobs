#!/usr/bin/env bash
# SSOT eval driver for the cell-type levels: eval named runs (newest matching
# .bestmodel.pickle) on a held-out set dir, dump per-model stats only (no plots, no Parquet
# -- note --stats-only alone still renders plots; --skip-plots is what suppresses them).
#
#   bash eval_on.sh <set> [--base] NAME...        # <set> = a dir under data/cell_types/
#   eval_on.sh remaining joint_cho_arpe19_lr0p005          # held-out lines
#   eval_on.sh hek --base backbone_hek_cho joint_cho_arpe19_lr0p005   # HEK regression vs base
#
# Output -> $BASE/eval_<set>/<name>/. DEVICE=cpu by default (pass DEVICE=gpu when idle).

BASE=${BASE:-/home/jean/bc_training_runs/cell_types}
DEVICE=${DEVICE:-cpu}
RUNS="$BASE/cell_types"
SET=$1; shift
DATA=paper-jobs/data/cell_types/$SET
EVAL="$BASE/eval_$SET"
BASEPK=${BASEPK:-paper-jobs/models/cell_types/hek_base_ctx_kl.bestmodel.pickle}

evalone() {  # $1 label  $2 pickle
  echo ">>> eval $1 ($DEVICE): $2"
  rm -rf "$EVAL/$1"    # clean: never let a stale signature subdir from an older pickle linger
  biocomp-eval --model-paths "$2" --eval-datasets "$DATA" -o "$EVAL/$1" --stats-only --skip-plots --device "$DEVICE"
}

[ "$1" = --base ] && { shift; evalone base "$BASEPK"; }
for name in "$@"; do
  pk=$(ls -t "$RUNS"/*-"$name"-*/training/*.bestmodel.pickle 2>/dev/null | head -1)
  test -n "$pk" || { echo "SKIP $name (no pickle)"; continue; }
  evalone "$name" "$pk"
done
echo "eval_on DONE"
