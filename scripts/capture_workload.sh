#!/usr/bin/env bash
# capture_workload.sh [N] [OUTPUT_CSV]
# Build a scheduling workload from the REAL processes on this machine.
#   arrival  = rank of the process by start time (oldest process arrives first)
#   burst    = proxy from resident memory: 1 + RSS_MB/8, capped at 20
#   priority = nice value + 20, lowest 0 (lower number = higher priority)
# This is an approximation used to feed real-looking data into the simulator.

N="${1:-8}"
OUT="${2:-data/scheduling/live_capture.csv}"

if ! [[ "$N" =~ ^[0-9]+$ ]] || [ "$N" -lt 1 ] || [ "$N" -gt 200 ]; then
  echo "N must be an integer between 1 and 200" >&2
  exit 1
fi

mkdir -p "$(dirname "$OUT")"
echo "pid,arrival,burst,priority" > "$OUT"

# oldest processes first (largest elapsed time first)
ps -eo pid=,ni=,rss=,etimes= --sort=-etimes 2>/dev/null | head -n "$N" |
awk '{
  burst = 1 + int($3 / 8192); if (burst > 20) burst = 20
  prio  = $2 + 20;            if (prio < 0) prio = 0
  printf "P%s,%d,%d,%d\n", $1, NR - 1, burst, prio
}' >> "$OUT"

echo "Wrote $(($(wc -l < "$OUT") - 1)) processes to $OUT"