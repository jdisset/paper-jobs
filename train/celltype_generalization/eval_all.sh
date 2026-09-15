#!/usr/bin/env bash
# Score every cell-line-generalization model on the full OTHER line, per-network, with
# `biocomp-eval --stats-only` (the grid_rmse field = pred gRMSE). Three arms:
#   A  anchors only        <RUNROOT>/*-<line>__none-*/training/*.bestmodel.pickle
#   B  anchors + HEK combo  <RUNROOT>/*-<line>__<combo>-*/training/*.bestmodel.pickle
#   C  HEK-only combo       paper-jobs/models/generalization/<combo>.bestmodel.pickle  (existing)
# Output tree: <EVALROOT>/<line>/<arm>__<cond>/<model_signature>/stats.json
# (aggregate_grmse.py collates these). Idempotent: skips a model already scored.
#
#   paper-jobs/deploy/roy run --no-tty -- bash paper-jobs/train/celltype_generalization/eval_all.sh [cho|arpe19|both]
# Run AFTER the training sweep finishes (so the GPU is free and all best-models exist).

set -uo pipefail
DEVICE=${DEVICE:-gpu}
EVALROOT=${EVALROOT:-/home/jean/bc_training_runs/celltype_generalization/eval}
# RUNROOT holds the trained Arm A/B run dirs; override when evaluating a pulled local mirror.
RUNROOT=${RUNROOT:-"${BIOCOMP_ROOT}/Training/raw/celltype_generalization/celltype_generalization"}
GENMODELS=${GENMODELS:-paper-jobs/models/generalization}
DATADIR=${DATADIR:-paper-jobs/data/cell_types}

COMBOS=(M Lc Lbl Lbr MLc MLbl MLbr LcLbl LcLbr LblLbr MLcLbl MLcLbr MLblLbr LcLblLbr MLcLblLbr
        SN SMN SLcN SLblN SLbrN SMLcN SMLblN SMLbrN SLcLblN SLcLbrN SLblLbrN SMLcLblN SMLcLbrN SMLblLbrN SLcLblLbrN SMLcLblLbrN)

want=${1:-both}; [ "$want" = both ] && LINES=(cho arpe19) || LINES=("$want")

evalone() {  # $1 line  $2 label(arm__cond)  $3 pickle
  local line=$1 label=$2 pk=$3
  local outdir="$EVALROOT/$line/$label"
  if ls "$outdir"/*/stats.json >/dev/null 2>&1; then echo "SKIP $line/$label (already scored)"; return; fi
  test -n "$pk" -a -f "$pk" || { echo "MISS  $line/$label (no pickle: $pk)"; return; }
  echo ">>> eval $line/$label ($DEVICE): $pk"
  biocomp-eval --model-paths "$pk" --eval-datasets "$DATADIR/eval_full_$line" \
    -o "$outdir" --stats-only --skip-plots --device "$DEVICE"
}

newest() { ls -t "$RUNROOT"/*-"$1"-*/training/*.bestmodel.pickle 2>/dev/null | head -1; }

# WEIGHTS set (e.g. "1.0 5.0") -> score ONLY Arm B at the weight-suffixed runs, label B__<cond>__w<weight>
# (Arm A is weight-invariant and Arm C has no anchors, so both are reused from the default round).
WEIGHTS=${WEIGHTS:-}

for line in "${LINES[@]}"; do
  if [ -n "$WEIGHTS" ]; then
    for w in $WEIGHTS; do for c in "${COMBOS[@]}"; do
      evalone "$line" "B__${c}__w${w}" "$(newest "${line}__${c}__w${w}")"
    done; done
  else
    evalone "$line" "A__none" "$(newest "${line}__none")"               # Arm A
    for c in "${COMBOS[@]}"; do
      evalone "$line" "B__$c" "$(newest "${line}__$c")"                 # Arm B (w=0.15)
      evalone "$line" "C__$c" "$GENMODELS/$c.bestmodel.pickle"          # Arm C (existing)
    done
  fi
done
echo "eval_all DONE (lines: ${LINES[*]}; weights: ${WEIGHTS:-default}; tree: $EVALROOT)"
