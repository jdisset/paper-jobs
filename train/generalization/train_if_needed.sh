#!/bin/bash
# Usage: train_if_needed.sh <base_dir> <cond_pattern> <n_needed> <train_command...>
BASE_DIR="$1"; shift
COND_PATTERN="$1"; shift
N_NEEDED="$1"; shift

n_done=$(find "$BASE_DIR" -maxdepth 1 -type d -name "*-${COND_PATTERN}-*" -exec test -f '{}/training/replicates/rep_0.model.pickle' \; -print 2>/dev/null | wc -l)

if [ "$n_done" -ge "$N_NEEDED" ]; then
    echo "SKIP: $COND_PATTERN already has $n_done completed runs (need $N_NEEDED)"
    exit 0
fi

echo "TRAIN: $COND_PATTERN has $n_done/$N_NEEDED runs, training..."
exec "$@"
