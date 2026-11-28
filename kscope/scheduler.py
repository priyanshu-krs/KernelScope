"""Module 1 - CPU scheduling.

Algorithms: FCFS, SJF (non-preemptive), SRTF (preemptive SJF),
Priority (non-preemptive and preemptive), Round Robin.
Lower priority number = higher priority.
"""
from collections import deque
from dataclasses import dataclass, field

from .utils import ValidationError, log, require_int

INF = float("inf")


@dataclass
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0


@dataclass
class SchedResult:
    algorithm: str
    gantt: list                      # [(pid or "IDLE", start, end)]
    metrics: dict                    # pid -> {completion, turnaround, waiting, response}
    avg_waiting: float = 0.0
    avg_turnaround: float = 0.0
    avg_response: float = 0.0
    cpu_utilization: float = 0.0     # percent
    throughput: float = 0.0          # processes per time unit
    context_switches: int = 0


# --------------------------------------------------------------------- helpers
def _add(gantt, pid, start, end):
    """Append a Gantt slice, merging with the previous one if it is the same pid."""
    if end <= start:
        return
    if gantt and gantt[-1][0] == pid and gantt[-1][2] == start:
        gantt[-1] = (pid, gantt[-1][1], end)
    else:
        gantt.append((pid, start, end))


def _finalize(name, procs, gantt, completion, first_start):
    metrics = {}
    for p in procs:
        tat = completion[p.pid] - p.arrival
        metrics[p.pid] = {
            "completion": completion[p.pid],
            "turnaround": tat,
            "waiting": tat - p.burst,
            "response": first_start[p.pid] - p.arrival,
        }
    n = len(procs)
    busy = sum(e - s for pid, s, e in gantt if pid != "IDLE")
    span = max(completion.values()) - min(p.arrival for p in procs)
    cpu_pids = [pid for pid, _, _ in gantt if pid != "IDLE"]
    switches = sum(1 for a, b in zip(cpu_pids, cpu_pids[1:]) if a != b)
    return SchedResult(
        algorithm=name, gantt=gantt, metrics=metrics,
        avg_waiting=sum(m["waiting"] for m in metrics.values()) / n,
        avg_turnaround=sum(m["turnaround"] for m in metrics.values()) / n,
        avg_response=sum(m["response"] for m in metrics.values()) / n,
        cpu_utilization=100.0 * busy / span if span else 100.0,
        throughput=n / span if span else float(n),
        context_switches=switches,
    )


def _check(procs):
    if not procs:
        raise ValidationError("No processes to schedule")
    if len({p.pid for p in procs}) != len(procs):
        raise ValidationError("Process ids must be unique")


# ------------------------------------------------------------ non-preemptive
def _nonpreemptive(procs, keyfn, name):
    _check(procs)
    order = {p.pid: i for i, p in enumerate(procs)}
    pending, time = list(procs), 0
    gantt, completion, first = [], {}, {}
    while pending:
        ready = [p for p in pending if p.arrival <= time]
        if not ready:
            nxt = min(p.arrival for p in pending)
            _add(gantt, "IDLE", time, nxt)
            time = nxt
            continue
        p = min(ready, key=lambda x: keyfn(x, order[x.pid]))
        first[p.pid] = time
        _add(gantt, p.pid, time, time + p.burst)
        time += p.burst
        completion[p.pid] = time
        pending.remove(p)
    return _finalize(name, procs, gantt, completion, first)


def fcfs(procs):
    return _nonpreemptive(procs, lambda p, i: (p.arrival, i), "FCFS")


def sjf(procs):
    return _nonpreemptive(procs, lambda p, i: (p.burst, p.arrival, i), "SJF")


def priority_np(procs):
    return _nonpreemptive(procs, lambda p, i: (p.priority, p.arrival, i), "Priority")


# ---------------------------------------------------------------- preemptive
def _preemptive(procs, keyfn, name):
    """Event-driven preemptive scheduler: re-decide at every arrival/completion."""
    _check(procs)
    order = {p.pid: i for i, p in enumerate(procs)}
    rem = {p.pid: p.burst for p in procs}
    time, done = 0, 0
    gantt, completion, first = [], {}, {}
    while done < len(procs):
        ready = [p for p in procs if p.arrival <= time and rem[p.pid] > 0]
        if not ready:
            nxt = min(p.arrival for p in procs if rem[p.pid] > 0)
            _add(gantt, "IDLE", time, nxt)
            time = nxt
            continue
        p = min(ready, key=lambda x: keyfn(x, rem[x.pid], order[x.pid]))
        first.setdefault(p.pid, time)
        next_arrival = min((q.arrival for q in procs if q.arrival > time), default=INF)
        run = min(rem[p.pid], next_arrival - time)
        _add(gantt, p.pid, time, time + run)
        time += run
        rem[p.pid] -= run
        if rem[p.pid] == 0:
            completion[p.pid] = time
            done += 1
    return _finalize(name, procs, gantt, completion, first)


def srtf(procs):
    return _preemptive(procs, lambda p, r, i: (r, p.arrival, i), "SRTF")


def priority_p(procs):
    return _preemptive(procs, lambda p, r, i: (p.priority, p.arrival, i), "Priority-P")


# ---------------------------------------------------------------- round robin
def round_robin(procs, quantum=4):
    _check(procs)
    quantum = require_int(quantum, "time quantum", minimum=1)
    ordered = sorted(enumerate(procs), key=lambda t: (t[1].arrival, t[0]))
    ordered = [p for _, p in ordered]
    rem = {p.pid: p.burst for p in procs}
    queue, i, time, done = deque(), 0, 0, 0
    gantt, completion, first = [], {}, {}

    def admit(upto):
        nonlocal i
        while i < len(ordered) and ordered[i].arrival <= upto:
            queue.append(ordered[i])
            i += 1

    while done < len(procs):
        admit(time)
        if not queue:
            nxt = ordered[i].arrival
            _add(gantt, "IDLE", time, nxt)
            time = nxt
            continue
        p = queue.popleft()
        first.setdefault(p.pid, time)
        run = min(quantum, rem[p.pid])
        _add(gantt, p.pid, time, time + run)
        time += run
        rem[p.pid] -= run
        admit(time)                 # arrivals during the slice queue BEFORE the preempted process
        if rem[p.pid] > 0:
            queue.append(p)
        else:
            completion[p.pid] = time
            done += 1
    return _finalize(f"RR(q={quantum})", procs, gantt, completion, first)


# ------------------------------------------------------------------ front end
ALGORITHMS = {
    "fcfs": fcfs, "sjf": sjf, "srtf": srtf,
    "priority": priority_np, "priority-p": priority_p,
}


def run_all(procs, quantum=4):
    """Run every algorithm on the same workload so results are comparable."""
    results = [fcfs(procs), sjf(procs), srtf(procs), priority_np(procs),
               priority_p(procs), round_robin(procs, quantum)]
    log.info("scheduler: ran %d algorithms on %d processes (q=%s)", len(results), len(procs), quantum)
    return results


def run_one(name, procs, quantum=4):
    name = name.lower()
    if name == "rr":
        return round_robin(procs, quantum)
    if name not in ALGORITHMS:
        raise ValidationError(f"Unknown algorithm '{name}'. Choose from: {', '.join(ALGORITHMS)}, rr")
    return ALGORITHMS[name](procs)


def gantt_text(result):
    """Render a Gantt chart as two aligned text lines."""
    bar, ticks = "|", ""
    for pid, start, end in result.gantt:
        width = max(len(pid) + 2, len(str(start)) + 1)
        bar += pid.center(width) + "|"
        ticks += str(start).ljust(width + 1)
    ticks += str(result.gantt[-1][2])
    return bar + "\n" + ticks