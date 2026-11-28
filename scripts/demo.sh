#!/usr/bin/env bash
# demo.sh - run every module non-interactively and save each output trace to
# outputs/traces/. These traces are the "output evidence" for the submission.
set -u
cd "$(dirname "$0")/.." || exit 1
mkdir -p outputs/traces

run() {                      # run NAME -- command...
  local name="$1"; shift
  echo ">>> $name"
  "$@" 2>&1 | tee "outputs/traces/${name}.txt"
  echo
}

PY="${PYTHON:-python3}"
run 01_sysinfo        $PY main.py sysinfo
run 02_schedule       $PY main.py schedule --file data/scheduling/textbook_4proc.csv --quantum 4
run 03_schedule_idle  $PY main.py schedule --file data/scheduling/bursty_idle_8proc.csv --quantum 3
run 04_memory_pages   $PY main.py memory --file data/memory/textbook_20.txt --frames 3 --show-steps
run 05_memory_belady  $PY main.py memory --file data/memory/belady.txt --frames 3
run 06_memory_fit     $PY main.py alloc --file data/memory/partitions.json
run 07_banker_safety  $PY main.py deadlock --file data/deadlock/banker_safe.json --mode safety
run 08_banker_request $PY main.py deadlock --file data/deadlock/banker_safe.json --mode request --pid P4 --req 3 3 0
run 09_deadlock_detect $PY main.py deadlock --file data/deadlock/detect_deadlocked.json --mode detect
run 10_disk           $PY main.py disk --file data/disk/classic_8.json
run 11_invalid_input  $PY main.py schedule --file data/does_not_exist.csv
run 12_analysis       $PY main.py analyze
$PY main.py screenshots
echo "Traces saved in outputs/traces/, screenshots in outputs/screenshots/"