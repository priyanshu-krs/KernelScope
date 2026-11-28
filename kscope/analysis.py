"""Phase-3 engine: run every module on every dataset, build tables, charts and
auto-generated technical observations into outputs/."""
from pathlib import Path

from . import charts, deadlock, disk, memory, scheduler
from .utils import (DATA_DIR, OUT_DIR, fmt_table, generate_locality_refs, load_deadlock_state, load_disk,
                    load_page_refs, load_partitions, load_processes, log, to_markdown, write_csv)

QUANTUM = 4


def _stem(path):
    return Path(path).stem


def sched_rows(results):
    return [[r.algorithm, f"{r.avg_waiting:.2f}", f"{r.avg_turnaround:.2f}", f"{r.avg_response:.2f}",
             f"{r.cpu_utilization:.1f}", f"{r.throughput:.3f}", r.context_switches] for r in results]


SCHED_HEAD = ["Algorithm", "Avg wait", "Avg TAT", "Avg resp", "CPU %", "Throughput", "Ctx switches"]


def analyse_scheduling(report):
    for path in sorted((DATA_DIR / "scheduling").glob("*.csv")):
        if path.name.startswith("live_"):      # live captures change every run; keep analysis reproducible
            continue
        procs = load_processes(path)
        results = scheduler.run_all(procs, QUANTUM)
        name = _stem(path)
        write_csv(OUT_DIR / "tables" / f"scheduling_{name}.csv", SCHED_HEAD, sched_rows(results))
        charts.plot_sched_comparison(results, name, OUT_DIR / "charts" / f"sched_{name}_comparison.png")
        charts.plot_gantt(results, name, OUT_DIR / "charts" / f"sched_{name}_gantt.png")
        best = min(results, key=lambda r: r.avg_waiting)
        worst = max(results, key=lambda r: r.avg_waiting)
        fcfs_wait = results[0].avg_waiting
        report.append(f"### Scheduling - `{name}` ({len(procs)} processes, quantum {QUANTUM})\n")
        report.append(to_markdown(SCHED_HEAD, sched_rows(results)))
        obs = (f"\n**Observation:** {best.algorithm} gave the lowest average waiting time "
               f"({best.avg_waiting:.2f}), {worst.algorithm} the highest ({worst.avg_waiting:.2f}).")
        if best.algorithm != "FCFS" and fcfs_wait:
            obs += f" That is {100 * (fcfs_wait - best.avg_waiting) / fcfs_wait:.0f}% better than FCFS."
        rr = results[-1]
        sjf_like = min(results[:-1], key=lambda r: r.avg_response)
        obs += (f" Round Robin had {rr.context_switches} context switches and a response time of "
                f"{rr.avg_response:.2f}, versus {sjf_like.avg_response:.2f} for {sjf_like.algorithm}.")
        idle = [g for g in results[0].gantt if g[0] == "IDLE"]
        if idle:
            obs += f" The CPU sat idle for {sum(e - s for _, s, e in idle)} units, so utilisation is below 100%."
        report.append(obs + "\n")


def analyse_memory(report):
    datasets = {p.stem: load_page_refs(p) for p in sorted((DATA_DIR / "memory").glob("*.txt"))}
    datasets["locality_200_generated"] = generate_locality_refs(200, 12, seed=42)
    for name, refs in datasets.items():
        curve = memory.fault_curve(refs, 8)
        head = ["Frames"] + [a.upper() for a in curve]
        rows = [[n] + [curve[a][n - 1] for a in curve] for n in range(1, 9)]
        write_csv(OUT_DIR / "tables" / f"memory_faults_{name}.csv", head, rows)
        charts.plot_fault_curve(curve, name, OUT_DIR / "charts" / f"memory_{name}_faults.png")
        report.append(f"### Page replacement - `{name}` ({len(refs)} references)\n")
        report.append(to_markdown(head, rows))
        at3 = {a: curve[a][2] for a in curve}
        obs = f"\n**Observation (3 frames):** " + ", ".join(f"{a.upper()} {v}" for a, v in at3.items()) + " faults."
        if at3["opt"] <= min(at3.values()):
            obs += " OPT is the lower bound, as theory predicts."
        belady = memory.detect_belady(refs, 8)
        if belady:
            a, b, fa, fb = belady
            obs += (f" **Belady's anomaly detected:** FIFO had {fa} faults with {a} frames but {fb} with {b}"
                    " - more memory made it worse.")
        report.append(obs + "\n")
    blocks, reqs = load_partitions(DATA_DIR / "memory" / "partitions.json")
    allocs = memory.allocate_all(blocks, reqs)
    rows = [[a.strategy, len(a.placements) - len(a.failed), a.failed or "-", a.holes,
             f"{a.external_fragmentation:.1f}"] for a in allocs]
    head = ["Strategy", "Placed", "Failed", "Remaining holes", "Ext. frag %"]
    write_csv(OUT_DIR / "tables" / "memory_fit_partitions.csv", head, rows)
    charts.plot_fragmentation(allocs, "partitions", OUT_DIR / "charts" / "memory_fit_comparison.png")
    report.append(f"### Contiguous allocation - blocks {blocks}, requests {reqs}\n")
    report.append(to_markdown(head, rows))
    ok = [a.strategy for a in allocs if not a.failed]
    report.append(f"\n**Observation:** strategies that placed every request: {', '.join(ok) or 'none'}. "
                  "The same request list can succeed or fail depending only on the placement policy.\n")


def analyse_deadlock(report):
    rows = []
    for path in sorted((DATA_DIR / "deadlock").glob("*.json")):
        s = load_deadlock_state(path)
        if s["max"] is not None:
            res = deadlock.is_safe(s["processes"], s["available"], s["max"], s["allocation"])
            rows.append([path.stem, "Banker's safety", "SAFE" if res.safe else "UNSAFE",
                         " -> ".join(res.sequence) if res.safe else "no safe sequence"])
        if s["request"] is not None:
            det = deadlock.detect_deadlock(s["processes"], s["available"], s["allocation"], s["request"])
            rows.append([path.stem, "Detection", "DEADLOCK" if det.deadlocked else "NO DEADLOCK",
                         ", ".join(det.deadlocked) or " -> ".join(det.finished_order)])
    head = ["Dataset", "Check", "Verdict", "Detail"]
    write_csv(OUT_DIR / "tables" / "deadlock_summary.csv", head, rows)
    report.append("### Deadlock handling\n")
    report.append(to_markdown(head, rows))
    report.append("\n**Observation:** avoidance (Banker's) answers *before* granting; detection answers *after* "
                  "the fact and names the stuck processes that must be recovered.\n")


def analyse_disk(report):
    head = ["Algorithm", "Total movement", "Avg seek", "Service order"]
    for path in sorted((DATA_DIR / "disk").glob("*.json")):
        reqs, h, cyl, direction = load_disk(path)
        results = disk.run_disk_all(reqs, h, cyl, direction)
        name = _stem(path)
        rows = [[r.algorithm, r.total_movement, f"{r.avg_seek:.1f}", " ".join(map(str, r.served))] for r in results]
        write_csv(OUT_DIR / "tables" / f"disk_{name}.csv", head, rows)
        charts.plot_disk_movement(results, name, OUT_DIR / "charts" / f"disk_{name}_movement.png")
        charts.plot_disk_paths(results, name, OUT_DIR / "charts" / f"disk_{name}_paths.png")
        report.append(f"### Disk scheduling - `{name}` (head {h}, {cyl} cylinders, {direction})\n")
        report.append(to_markdown(head, rows))
        best = min(results, key=lambda r: r.total_movement)
        worst = max(results, key=lambda r: r.total_movement)
        report.append(f"\n**Observation:** {best.algorithm} moved the head least ({best.total_movement}), "
                      f"{worst.algorithm} most ({worst.total_movement}). SSTF is greedy and can starve far requests; "
                      "SCAN/C-SCAN trade some distance for bounded waiting.\n")


def run_full_analysis():
    """Run everything; return path of the generated Markdown summary."""
    report = ["# KernelScope - Automated Analysis Summary\n",
              "Generated by `python main.py analyze`. Tables are also saved as CSV in `outputs/tables/`, "
              "charts in `outputs/charts/`.\n"]
    for title, fn in (("## 1. CPU Scheduling\n", analyse_scheduling), ("## 2. Memory Management\n", analyse_memory),
                      ("## 3. Deadlock Handling\n", analyse_deadlock), ("## 4. Disk Scheduling\n", analyse_disk)):
        report.append(title)
        fn(report)
    out = OUT_DIR / "analysis_summary.md"
    out.write_text("\n".join(report), encoding="utf-8")
    log.info("analysis: wrote %s", out)
    return out