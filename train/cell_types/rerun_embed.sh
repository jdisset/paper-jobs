#!/usr/bin/env bash
# Re-run embed-only (Level 2b) with the codebook row-freeze fix, warm-starting a named
# backbone, then eval on `remaining`. Tests the fix: per-row freezing should stop line-A
# forgetting (A's eRMSE stays at the backbone's) while line B adapts from its 5 partial
# circuits. Compare against the backbone (line A floor) and the old broken embed run.
#
#   paper-jobs/deploy/roy run --no-tty -- bash paper-jobs/train/cell_types/rerun_embed.sh [LINE_A] [BACKBONE_SUBSTR] [TAG]
#
# LINE_A default cho; BACKBONE_SUBSTR default backbone_hek_<LINE_A>; TAG default fix.

BASE=${BASE:-/home/jean/bc_training_runs/cell_types}
SEED=${SEED:-1}
LA=${1:-cho}; SUB=${2:-backbone_hek_${LA}}; TAG=${3:-fix}
LB=$([ "$LA" = cho ] && echo arpe19 || echo cho)
J=paper-jobs/train/cell_types; RUNS="$BASE/cell_types"

BK=$(ls -t "$RUNS"/*-"$SUB"-*/training/*.bestmodel.pickle 2>/dev/null | head -1)
test -n "$BK" || { echo "no backbone pickle matching '$SUB'"; exit 1; }
name="embed_${LB}_on_${LA}_${TAG}"
echo ">>> embed $LB on $LA (warm-start $BK) -> $name"
biocomp-train +"$J/embed.yaml" ++line_a="$LA" ++init_from="$BK" ++seed="$SEED" ++runname="$name" --base-dir="$BASE"
DEVICE=gpu bash "$J/eval_on.sh" remaining "$name"
echo "rerun_embed DONE ($name)"
