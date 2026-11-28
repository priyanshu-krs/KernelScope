#!/usr/bin/env bash
# sysinfo.sh - print a snapshot of the REAL machine as key=value lines.
# Python (kscope/main.py) calls this through subprocess and shows it next to the
# simulated results, so students can compare real OS numbers with simulations.

echo "hostname=$(hostname 2>/dev/null || echo unknown)"
echo "kernel=$(uname -sr 2>/dev/null || echo unknown)"
echo "cpu_cores=$(nproc 2>/dev/null || echo unknown)"

# Memory in MB from `free`
if command -v free >/dev/null 2>&1; then
  free -m | awk '/^Mem:/  {print "mem_total_mb="$2"\nmem_used_mb="$3"\nmem_free_mb="$4}
                 /^Swap:/ {print "swap_total_mb="$2"\nswap_used_mb="$3}'
else
  echo "mem_total_mb=unknown"
fi

# Load average (1, 5, 15 minutes)
if [ -r /proc/loadavg ]; then
  read -r l1 l5 l15 _ < /proc/loadavg
  echo "load_1m=$l1"; echo "load_5m=$l5"; echo "load_15m=$l15"
fi

# Root filesystem usage in MB
if command -v df >/dev/null 2>&1; then
  df -Pm / | awk 'NR==2 {print "disk_total_mb="$2"\ndisk_used_mb="$3"\ndisk_used_pct="$5}'
fi

# Number of running processes
echo "process_count=$(ps -e --no-headers 2>/dev/null | wc -l)"