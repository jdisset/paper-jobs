#!/usr/bin/env bash
# Full cell-type transfer sweep on roy: both A/B permutations, L2 (backbone -> embed) + L3 (joint).
# Each permutation is isolated (a failure in one line does not block the other). The env
# (conda / cwd / BIOCOMP_*) is provided by `paper-jobs/deploy/roy run`. L1 zero-shot is a
# separate eval (see README). Embed warm-starts the just-trained backbone, located by glob.
#
#   paper-jobs/deploy/roy run --no-tty -- bash paper-jobs/train/cell_types/run_sweep.sh
#
# Knobs (env): BASE (output base-dir), SEED.

BASE=${BASE:-/home/jean/bc_training_runs/cell_types}
SEED=${SEED:-1}
J=paper-jobs/train/cell_types
RUNS="$BASE/cell_types"   # biocomp-train appends experiment_name (=cell_types) under --base-dir

latest_pickle() {  # newest *.bestmodel.pickle under the newest run dir matching glob *$1*
  local d
  d=$(ls -dt "$RUNS"/*"$1"*/ 2>/dev/null | head -1) || return 1
  ls -t "${d}training/"*.bestmodel.pickle 2>/dev/null | head -1
}

one_permutation() {
  local LA=$1
  set -e
  echo ">>> [$LA] L2a backbone (HEK + full $LA)"
  biocomp-train +"$J/backbone.yaml" ++line_a="$LA" ++seed="$SEED" --base-dir="$BASE"
  local BK; BK=$(latest_pickle "-backbone_hek_${LA}-")
  test -n "$BK" || { echo "[$LA] ERROR: backbone pickle not found"; return 1; }
  echo ">>> [$LA] backbone pickle: $BK"
  echo ">>> [$LA] L2b embed (freeze backbone, adapt held-out line)"
  biocomp-train +"$J/embed.yaml" ++line_a="$LA" ++init_from="$BK" ++seed="$SEED" --base-dir="$BASE"
  echo ">>> [$LA] L3 joint (HEK + full $LA + partial held-out)"
  biocomp-train +"$J/joint.yaml" ++line_a="$LA" ++seed="$SEED" --base-dir="$BASE"
  echo ">>> [$LA] DONE"
}

for LA in cho arpe19; do
  echo "######## permutation line_a=$LA ########"
  ( one_permutation "$LA" ) || echo "######## permutation $LA FAILED ########"
done
echo "######## sweep complete ########"
