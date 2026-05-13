#!/usr/bin/env bash
# Scaling-under-concurrency reproducer.
#
# Launches N copies of the same biocomp-plot profile target IN PARALLEL,
# times each one independently, and reports per-job wall time. If concurrency
# scales linearly, all N times will be roughly equal to a single-job baseline.
# If something pathological happens (memory pressure / IPC / cache contention)
# you'll see per-job wall times grow with N.
#
# Usage:
#   ./concurrency.sh 1 dim                     # baseline
#   ./concurrency.sh 5 dim                     # 5x parallel (matches eval's S-cluster)
#   ./concurrency.sh 5 s30                     # 5x parallel, real S workload
#   MODEL=SN ./concurrency.sh 5 dim
#   PYSPY=1 ./concurrency.sh 5 dim             # also py-spy record one child for 60s
#   VMSTAT=1 ./concurrency.sh 5 dim            # also sample vmstat throughout
#
# Output:
#   /tmp/concurrency_run_<pid>/
#     job-0/    job-1/    ...   job-N-1/      ← per-child working dirs
#     timings.txt                              ← per-child wall time + summary
#     vmstat.log                               ← if VMSTAT=1
#     pyspy_<pid>.svg                          ← if PYSPY=1

set -u
N="${1:-1}"
TARGET="${2:-dim}"
MODEL="${MODEL:-SMLcLblLbrN}"

case "$TARGET" in
  dim)   ENTRY="paper-jobs/plot/profile/dim_sample_pred.yaml" ;;
  heavy) ENTRY="paper-jobs/plot/profile/heavy_s_pred.yaml" ;;
  s30)   ENTRY="paper-jobs/plot/profile/s30_pred.yaml" ;;
  *) echo "unknown target: $TARGET (expected 'dim' | 'heavy' | 's30')" >&2; exit 2 ;;
esac

cd "$(dirname "$0")/../../.."  # repo root
RUN_DIR="/tmp/concurrency_run_$$"
mkdir -p "$RUN_DIR"
TIMINGS="$RUN_DIR/timings.txt"
echo "run_dir: $RUN_DIR" | tee "$TIMINGS"
echo "N=$N target=$TARGET model=$MODEL" | tee -a "$TIMINGS"
echo "started: $(date -Is)" | tee -a "$TIMINGS"
echo | tee -a "$TIMINGS"

# Optional vmstat in background
if [[ -n "${VMSTAT:-}" ]]; then
  vmstat -t 2 > "$RUN_DIR/vmstat.log" &
  VMSTAT_PID=$!
fi

# Launch N parallel children. Each writes start/end timestamps to timings.txt.
PIDS=()
for i in $(seq 0 $((N-1))); do
  (
    JOB_DIR="$RUN_DIR/job-$i"
    mkdir -p "$JOB_DIR"
    TS_START=$(date +%s.%N)
    JAX_PLATFORMS=cpu CUDA_VISIBLE_DEVICES= biocomp-plot \
      "+${ENTRY}" \
      "++model_cond=${MODEL}" \
      "++output_dir=${JOB_DIR}" \
      > "$JOB_DIR/stdout.log" 2>&1
    EC=$?
    TS_END=$(date +%s.%N)
    DUR=$(awk "BEGIN { printf \"%.1f\", $TS_END - $TS_START }")
    echo "child $i  pid=$BASHPID  duration=${DUR}s  exit=$EC" >> "$TIMINGS"
  ) &
  PIDS+=($!)
done

# Optional py-spy attach to first child (after biocomp-plot subprocess shows up)
if [[ -n "${PYSPY:-}" ]]; then
  ( sleep 8  # let JIT compile start
    SAMPLE_PID=$(pgrep -nf "biocomp-plot.*${ENTRY}")
    if [[ -n "$SAMPLE_PID" ]]; then
      echo "py-spy attaching to pid $SAMPLE_PID for 60s" >> "$TIMINGS"
      sudo py-spy record -d 60 --pid "$SAMPLE_PID" -o "$RUN_DIR/pyspy_${SAMPLE_PID}.svg" \
        > "$RUN_DIR/pyspy.log" 2>&1 || true
    fi
  ) &
  PYSPY_BG=$!
fi

# Wait for all children
for pid in "${PIDS[@]}"; do wait "$pid"; done
[[ -n "${VMSTAT:-}" ]] && kill "$VMSTAT_PID" 2>/dev/null
[[ -n "${PYSPY:-}" ]]  && wait "$PYSPY_BG" 2>/dev/null

echo | tee -a "$TIMINGS"
echo "ended: $(date -Is)" | tee -a "$TIMINGS"
echo | tee -a "$TIMINGS"

# Summary
echo "=== summary ===" | tee -a "$TIMINGS"
awk '/^child/ { sub(/s$/,"",$5); split($5,a,"="); print a[2] }' "$TIMINGS" | \
  awk '{ s+=$1; if(min==""||$1<min)min=$1; if($1>max)max=$1; n++ }
       END { if(n) printf "n=%d  min=%.1fs  max=%.1fs  avg=%.1fs\n", n, min, max, s/n }' \
  | tee -a "$TIMINGS"

echo
echo "Results in $RUN_DIR"
[[ -n "${VMSTAT:-}" ]] && echo "  vmstat -> $RUN_DIR/vmstat.log"
[[ -n "${PYSPY:-}"  ]] && echo "  pyspy  -> $RUN_DIR/pyspy_*.svg"
