#!/usr/bin/env bash
# Single-shot profile run of the topology-class eval pipeline.
#
# Two profile targets:
#   dim   — paper-jobs/plot/profile/dim_sample_pred.yaml
#           4 networks (1D x2, 2D, 3D) — the canonical representative sample
#   heavy — paper-jobs/plot/profile/heavy_s_pred.yaml
#           1 heavy 3-input S-class network (~575k pts) — long-tail worst case
#
# Usage:
#   ./run.sh                                 # default: dim sample, model SMLcLblLbrN
#   ./run.sh SN                              # any v3b condition code
#   ./run.sh SN /tmp/mydir                   # custom output dir
#   ./run.sh SMLcLblLbrN /tmp/heavy heavy    # heavy single-S network instead of dim sample
#   PYINSTRUMENT=1 ./run.sh                  # wrap in pyinstrument
#   PROFILE_OUT=foo.html PYINSTRUMENT=1 ./run.sh SMLcLblLbrN /tmp/h heavy
#
# Outputs land in $OUTDIR/<model_sig>/{pdf,svg}/<dataset_name>/<network>.{pdf,svg}
# plus optional pyinstrument HTML at $PROFILE_OUT.

set -e
MODEL_COND="${1:-SMLcLblLbrN}"
OUTDIR="${2:-/tmp/profile_run}"
TARGET="${3:-dim}"   # 'dim' or 'heavy'

case "$TARGET" in
  dim)   ENTRY="paper-jobs/plot/profile/dim_sample_pred.yaml" ;;
  heavy) ENTRY="paper-jobs/plot/profile/heavy_s_pred.yaml" ;;
  s30)   ENTRY="paper-jobs/plot/profile/s30_pred.yaml" ;;
  *) echo "unknown target: $TARGET (expected 'dim' | 'heavy' | 's30')" >&2; exit 2 ;;
esac

cd "$(dirname "$0")/../../.."   # repo root

cmd=( biocomp-plot
  "+${ENTRY}"
  "++model_cond=${MODEL_COND}"
  "++output_dir=${OUTDIR}"
)

env_prefix=( JAX_PLATFORMS=cpu CUDA_VISIBLE_DEVICES= )

if [[ -n "${PYINSTRUMENT:-}" ]]; then
  PROFILE_OUT="${PROFILE_OUT:-/tmp/profile_${TARGET}_${MODEL_COND}.html}"
  echo "Profiling under pyinstrument -> ${PROFILE_OUT}"
  exec env "${env_prefix[@]}" pyinstrument \
    --renderer html \
    --outfile "${PROFILE_OUT}" \
    -m biocomptools.plot \
    -- "${cmd[@]:1}"   # drop the leading 'biocomp-plot' since we're calling the module
else
  echo "Running: ${env_prefix[@]} ${cmd[@]}"
  exec env "${env_prefix[@]}" "${cmd[@]}"
fi
