#!/usr/bin/env python3
"""KernelScope - an integrated OS resource-management simulator.

Run `python main.py` for the interactive menu, or use sub-commands:
    schedule | memory | alloc | deadlock | disk | analyze | sysinfo | workload | genrefs | screenshots | log
Run `python main.py <command> -h` for options.
"""
import argparse
import os
import platform
import shutil
import sys
from pathlib import Path

from kscope import analysis, charts, deadlock, disk, memory, scheduler
from kscope.utils import (DATA_DIR, LOG_DIR, OUT_DIR, BashError, KernelScopeError, ValidationError,
                          fmt_table, generate_locality_refs, load_deadlock_state, load_disk, load_page_refs,
                          load_partitions, load_processes, log, require_int, run_script)

BANNER = r"""
 _  __                    _  ____
| |/ /___ _ __ _ __   ___| |/ ___|  ___ ___  _ __   ___
| ' // _ \ '__| '_ \ / _ \ |\___ \ / __/ _ \| '_ \ / _ \
| . \  __/ |  | | | |  __/ | ___) | (_| (_) | |_) |  __/
|_|\_\___|_|  |_| |_|\___|_||____/ \___\___/| .__/ \___|
        OS Resource-Management Simulator     |_|
"""


# ============================================================ display helpers
def show_schedule(results, detail=False):
    for r in results:
        print(f"\n=== {r.algorithm} ===")
        print(scheduler.gantt_text(r))
        if detail:
            rows = [[pid, m["completion"], m["turnaround"], m["waiting"], m["response"]]
                    for pid, m in sorted(r.metrics.items())]
            print(fmt_table(["PID", "Completion", "Turnaround", "Waiting", "Response"], rows))
    print("\n--- Comparison ---")
    print(fmt_table(analysis.SCHED_HEAD, analysis.sched_rows(results)))
    best = min(results, key=lambda r: r.avg_waiting)
    print(f"Lowest average waiting time: {best.algorithm} ({best.avg_waiting:.2f})")


def show_pages(results, show_steps=False):
    if show_steps:
        for r in results:
            print(f"\n=== {r.algorithm} - {r.frames} frames ===")
            rows = [[page, " ".join(map(str, fr)), "FAULT" if f else "hit"] for page, fr, f in r.steps]
            print(fmt_table(["Page", "Frames", "Result"], rows))
    rows = [[r.algorithm, r.frames, r.faults, r.hits, f"{100 * r.fault_rate:.1f}%", f"{100 * r.hit_ratio:.1f}%"]
            for r in results]
    print("\n--- Page replacement summary ---")
    print(fmt_table(["Algorithm", "Frames", "Faults", "Hits", "Fault rate", "Hit ratio"], rows))


def show_alloc(blocks, requests, results):
    print(f"Free blocks: {blocks}\nRequests:    {requests}\n")
    rows = []
    for a in results:
        placed = ", ".join(f"{s}->B{i}" if i is not None else f"{s}->FAIL" for s, i in a.placements)
        rows.append([a.strategy, placed, a.holes, f"{a.external_fragmentation:.1f}%"])
    print(fmt_table(["Strategy", "Placements", "Remaining holes", "Ext. fragmentation"], rows))


def show_safety(state, res):
    print("Need matrix (Max - Allocation):")
    print(fmt_table(["Proc"] + state["resources"],
                    [[n] + row for n, row in zip(state["processes"], res.need)]))
    for line in res.steps:
        print("  " + line)
    print("\nRESULT:", "SAFE, sequence <" + ", ".join(res.sequence) + ">" if res.safe else "UNSAFE state")


def show_disk(results, head, direction):
    rows = [[r.algorithm, r.total_movement, f"{r.avg_seek:.1f}", " ".join(map(str, r.served))] for r in results]
    print(f"Head starts at {head}, direction {direction}")
    print(fmt_table(["Algorithm", "Total movement", "Avg seek", "Service order"], rows))
    best = min(results, key=lambda r: r.total_movement)
    print(f"Least head movement: {best.algorithm} ({best.total_movement})")


# ================================================================== commands
def cmd_schedule(a):
    procs = load_processes(a.file)
    q = require_int(a.quantum, "quantum", minimum=1)
    results = scheduler.run_all(procs, q) if a.algo == "all" else [scheduler.run_one(a.algo, procs, q)]
    show_schedule(results, a.detail)


def cmd_memory(a):
    refs = load_page_refs(a.file)
    frames = require_int(a.frames, "frames", minimum=1, maximum=1000)
    results = memory.run_page_all(refs, frames) if a.algo == "all" else [memory.run_page_one(a.algo, refs, frames)]
    show_pages(results, a.show_steps)
    belady = memory.detect_belady(refs, 8)
    if belady and a.algo in ("all", "fifo"):
        x, y, fx, fy = belady
        print(f"\nNOTE: Belady's anomaly - FIFO has {fx} faults with {x} frames but {fy} with {y}.")


def cmd_alloc(a):
    blocks, reqs = load_partitions(a.file)
    show_alloc(blocks, reqs, memory.allocate_all(blocks, reqs))


def cmd_deadlock(a):
    s = load_deadlock_state(a.file)
    names = s["processes"]
    if a.mode == "detect":
        if s["request"] is None:
            raise ValidationError("Detection mode needs a 'request' matrix in the file")
        det = deadlock.detect_deadlock(names, s["available"], s["allocation"], s["request"])
        for line in det.steps:
            print("  " + line)
        print("\nRESULT:", f"DEADLOCK among {', '.join(det.deadlocked)}" if det.deadlocked else "no deadlock")
        return
    if s["max"] is None:
        raise ValidationError("This mode needs a 'max' matrix in the file")
    if a.mode == "safety":
        show_safety(s, deadlock.is_safe(names, s["available"], s["max"], s["allocation"]))
    else:
        if not a.pid or not a.req:
            raise ValidationError("request mode needs --pid and --req, e.g. --pid P1 --req 1 0 2")
        req = [require_int(v, "request value", minimum=0) for v in a.req]
        res = deadlock.request_resources(names, a.pid, req, s["available"], s["max"], s["allocation"])
        print(f"{a.pid} requests {req}")
        if res.safety:
            for line in res.safety.steps:
                print("  " + line)
        print("\nRESULT:", res.reason)
        log.info("deadlock: request %s %s -> %s", a.pid, req, "granted" if res.granted else "denied")


def cmd_disk(a):
    reqs, head, cyl, direction = load_disk(a.file)
    cr = not a.no_return_jump
    results = (disk.run_disk_all(reqs, head, cyl, direction, cr) if a.algo == "all"
               else [disk.run_disk_one(a.algo, reqs, head, cyl, direction, cr)])
    show_disk(results, head, direction)


def cmd_analyze(a):
    out = analysis.run_full_analysis()
    tables = len(list((OUT_DIR / "tables").glob("*.csv")))
    pics = len(list((OUT_DIR / "charts").glob("*.png")))
    print(f"Analysis complete: {tables} tables, {pics} charts.")
    print(f"Summary report : {out}")
    print(f"Tables folder  : {OUT_DIR / 'tables'}\nCharts folder  : {OUT_DIR / 'charts'}")


def _python_sysinfo():
    """Fallback when Bash is not available (e.g. plain Windows)."""
    total, used, _ = shutil.disk_usage(Path.home().anchor or "/")
    return {"hostname": platform.node(), "kernel": f"{platform.system()} {platform.release()}",
            "cpu_cores": os.cpu_count(), "disk_total_mb": total // 2**20, "disk_used_mb": used // 2**20,
            "source": "python fallback"}


def cmd_sysinfo(a):
    try:
        text = run_script("sysinfo.sh")
        info = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
        info["source"] = "bash script"
    except BashError as exc:
        print(f"[note] Bash helper unavailable ({exc}); using Python fallback.")
        log.warning("sysinfo: bash unavailable: %s", exc)
        info = _python_sysinfo()
    print(fmt_table(["Property", "Value"], [[k, v] for k, v in info.items()]))


def cmd_workload(a):
    n = require_int(a.n, "n", minimum=1, maximum=200)
    out = a.out
    print(run_script("capture_workload.sh", n, out).strip())
    print(Path(out).read_text())
    print(f"Now try:  python main.py schedule --file {out}")


def cmd_genrefs(a):
    refs = generate_locality_refs(a.n, a.pages, a.seed)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(f"# generated: n={a.n} pages={a.pages} seed={a.seed}\n" + " ".join(map(str, refs)) + "\n")
    print(f"Wrote {len(refs)} references to {a.out}")


def cmd_screenshots(a):
    """Turn saved traces (outputs/traces/*.txt) into terminal-style PNG screenshots."""
    traces = sorted((OUT_DIR / "traces").glob("*.txt"))
    if not traces:
        raise ValidationError("No traces found. Run ./run.sh demo first.")
    for t in traces:
        charts.render_terminal_png(t.read_text(errors="replace"), OUT_DIR / "screenshots" / f"{t.stem}.png",
                                   title=f"$ kernelscope  [{t.stem}]")
    print(f"Created {len(traces)} screenshots in {OUT_DIR / 'screenshots'}")


def cmd_log(a):
    path = LOG_DIR / "activity.log"
    if not path.is_file():
        raise ValidationError("No log yet - run something first")
    print("\n".join(path.read_text(encoding="utf-8").splitlines()[-require_int(a.tail, "tail", minimum=1):]))


# ===================================================================== menu
def ask(prompt, default=None):
    try:
        raw = input(f"{prompt}" + (f" [{default}]" if default is not None else "") + ": ").strip()
    except EOFError:
        print("\nInput closed - exiting.")
        raise SystemExit(0)
    return raw or (str(default) if default is not None else "")


def choose_file(kind, pattern):
    files = sorted((DATA_DIR / kind).glob(pattern))
    print(f"\nSample {kind} datasets:")
    for i, f in enumerate(files, 1):
        print(f"  {i}. {f.name}")
    print("  (or type a path to your own file)")
    pick = ask("Choose", 1)
    if pick.isdigit():
        idx = int(pick)
        if not 1 <= idx <= len(files):
            raise ValidationError(f"Choice must be between 1 and {len(files)}")
        return files[idx - 1]
    return Path(pick)


def menu_deadlock():
    path = choose_file("deadlock", "*.json")
    mode = ask("Mode: 1=safety  2=request  3=detect", 1)
    ns = argparse.Namespace(file=path, mode={"1": "safety", "2": "request", "3": "detect"}.get(mode, ""),
                            pid=None, req=None)
    if not ns.mode:
        raise ValidationError("Mode must be 1, 2 or 3")
    if ns.mode == "request":
        ns.pid = ask("Process id (e.g. P1)")
        ns.req = ask("Request vector, space separated (e.g. 1 0 2)").split()
    cmd_deadlock(ns)


def menu():
    print(BANNER)
    actions = {
        "1": ("CPU scheduling (FCFS/SJF/SRTF/Priority/RR)", lambda: cmd_schedule(argparse.Namespace(
            file=choose_file("scheduling", "*.csv"), quantum=ask("Time quantum", 4), algo="all", detail=True))),
        "2": ("Page replacement (FIFO/LRU/OPT/Clock)", lambda: cmd_memory(argparse.Namespace(
            file=choose_file("memory", "*.txt"), frames=ask("Number of frames", 3), algo="all", show_steps=False))),
        "3": ("Contiguous memory allocation (first/best/worst fit)", lambda: cmd_alloc(argparse.Namespace(
            file=DATA_DIR / "memory" / "partitions.json"))),
        "4": ("Deadlock (Banker's / request / detection)", menu_deadlock),
        "5": ("Disk scheduling (FCFS/SSTF/SCAN/C-SCAN/LOOK/C-LOOK)", lambda: cmd_disk(argparse.Namespace(
            file=choose_file("disk", "*.json"), algo="all", no_return_jump=False))),
        "6": ("Run FULL analysis (tables + charts + summary)", lambda: cmd_analyze(None)),
        "7": ("Real system snapshot (Bash)", lambda: cmd_sysinfo(None)),
        "8": ("Build workload from REAL processes (Bash) and schedule it", lambda: (
            cmd_workload(argparse.Namespace(n=ask("How many processes", 8), out="data/scheduling/live_capture.csv")),
            cmd_schedule(argparse.Namespace(file="data/scheduling/live_capture.csv", quantum=4, algo="all",
                                            detail=False)))),
        "9": ("View activity log (last 15 lines)", lambda: cmd_log(argparse.Namespace(tail=15))),
    }
    while True:
        print("\n========== MAIN MENU ==========")
        for k, (label, _) in actions.items():
            print(f" {k}. {label}")
        print(" 0. Exit")
        choice = ask("Select an option")
        if choice == "0":
            print("Goodbye.")
            return 0
        if choice not in actions:
            print("[ERROR] Please enter a number from the menu.")
            log.warning("menu: invalid choice %r", choice)
            continue
        log.info("menu: option %s (%s)", choice, actions[choice][0])
        try:
            actions[choice][1]()
        except KernelScopeError as exc:           # a bad input must not kill the menu
            print(f"[ERROR] {exc}")
            log.error("menu option %s failed: %s", choice, exc)


# ====================================================================== CLI
def build_parser():
    p = argparse.ArgumentParser(prog="kernelscope", description=__doc__.strip().splitlines()[0])
    sub = p.add_subparsers(dest="cmd")

    s = sub.add_parser("schedule", help="CPU scheduling comparison")
    s.add_argument("--file", required=True)
    s.add_argument("--quantum", default=4)
    s.add_argument("--algo", default="all", help="all|fcfs|sjf|srtf|priority|priority-p|rr")
    s.add_argument("--detail", action="store_true", help="per-process table")
    s.set_defaults(fn=cmd_schedule)

    m = sub.add_parser("memory", help="page replacement")
    m.add_argument("--file", required=True)
    m.add_argument("--frames", default=3)
    m.add_argument("--algo", default="all", help="all|fifo|lru|opt|clock")
    m.add_argument("--show-steps", action="store_true")
    m.set_defaults(fn=cmd_memory)

    al = sub.add_parser("alloc", help="first/best/worst-fit allocation")
    al.add_argument("--file", required=True)
    al.set_defaults(fn=cmd_alloc)

    d = sub.add_parser("deadlock", help="Banker's algorithm / detection")
    d.add_argument("--file", required=True)
    d.add_argument("--mode", choices=["safety", "request", "detect"], default="safety")
    d.add_argument("--pid")
    d.add_argument("--req", nargs="+")
    d.set_defaults(fn=cmd_deadlock)

    k = sub.add_parser("disk", help="disk scheduling")
    k.add_argument("--file", required=True)
    k.add_argument("--algo", default="all", help="all|fcfs|sstf|scan|cscan|look|clook")
    k.add_argument("--no-return-jump", action="store_true", help="do not count C-SCAN/C-LOOK return jump")
    k.set_defaults(fn=cmd_disk)

    sub.add_parser("analyze", help="full analysis").set_defaults(fn=cmd_analyze)
    sub.add_parser("sysinfo", help="real system snapshot via Bash").set_defaults(fn=cmd_sysinfo)

    w = sub.add_parser("workload", help="build a workload from real processes via Bash")
    w.add_argument("--n", default=8)
    w.add_argument("--out", default="data/scheduling/live_capture.csv")
    w.set_defaults(fn=cmd_workload)

    g = sub.add_parser("genrefs", help="generate a locality-based page reference string")
    g.add_argument("--n", default=200)
    g.add_argument("--pages", default=12)
    g.add_argument("--seed", default=42, type=int)
    g.add_argument("--out", default="data/memory/generated.txt")
    g.set_defaults(fn=cmd_genrefs)

    sub.add_parser("screenshots", help="render saved traces as PNG screenshots").set_defaults(fn=cmd_screenshots)

    lg = sub.add_parser("log", help="show the end of the activity log")
    lg.add_argument("--tail", default=20)
    lg.set_defaults(fn=cmd_log)
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if not args.cmd:
            return menu()
        log.info("cli: %s", " ".join(sys.argv[1:]))
        args.fn(args)
        return 0
    except KernelScopeError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        log.error("%s", exc)
        return 2
    except KeyboardInterrupt:
        print("\nInterrupted.")
        return 130
    except Exception as exc:                      # last line of defence: log it, never show a traceback
        print(f"[ERROR] Unexpected failure: {exc}", file=sys.stderr)
        log.exception("unexpected failure")
        return 1


if __name__ == "__main__":
    sys.exit(main())