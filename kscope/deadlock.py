"""Module 3 - Deadlock handling.

* Banker's algorithm safety check (deadlock avoidance)
* Resource-request algorithm (grant only if the resulting state is safe)
* Deadlock detection (Allocation + Request matrices)
"""
from dataclasses import dataclass, field

from .utils import ValidationError, log


@dataclass
class SafetyResult:
    safe: bool
    sequence: list                      # process names in safe order (partial if unsafe)
    need: list                          # Need = Max - Allocation
    steps: list = field(default_factory=list)   # human-readable trace


def compute_need(maximum, allocation):
    return [[m - a for m, a in zip(mr, ar)] for mr, ar in zip(maximum, allocation)]


def is_safe(names, available, maximum, allocation):
    """Banker's safety algorithm. Returns SafetyResult with a trace of every step."""
    need = compute_need(maximum, allocation)
    work = list(available)
    finished = [False] * len(names)
    sequence, steps = [], [f"Start: Work = {work}"]
    progress = True
    while progress:
        progress = False
        for i, name in enumerate(names):
            if not finished[i] and all(n <= w for n, w in zip(need[i], work)):
                work = [w + a for w, a in zip(work, allocation[i])]
                finished[i] = True
                sequence.append(name)
                steps.append(f"{name}: Need {need[i]} <= Work, runs to completion, releases -> Work = {work}")
                progress = True
    safe = all(finished)
    if not safe:
        stuck = [n for n, f in zip(names, finished) if not f]
        steps.append(f"No further process can proceed. Stuck: {stuck}")
    log.info("deadlock: safety check -> %s", "SAFE" if safe else "UNSAFE")
    return SafetyResult(safe, sequence, need, steps)


@dataclass
class RequestResult:
    granted: bool
    reason: str
    safety: SafetyResult = None


def request_resources(names, pid, request, available, maximum, allocation):
    """Resource-request algorithm: tentatively grant, then test safety."""
    if pid not in names:
        raise ValidationError(f"Unknown process '{pid}'. Known: {', '.join(names)}")
    if len(request) != len(available):
        raise ValidationError(f"Request needs {len(available)} values, got {len(request)}")
    if any(r < 0 for r in request):
        raise ValidationError("Request values must be non-negative")
    i = names.index(pid)
    need = compute_need(maximum, allocation)
    if any(r > n for r, n in zip(request, need[i])):
        return RequestResult(False, f"{pid} exceeded its maximum claim (Need = {need[i]})")
    if any(r > a for r, a in zip(request, available)):
        return RequestResult(False, f"Resources not available now (Available = {available}); {pid} must wait")
    new_avail = [a - r for a, r in zip(available, request)]
    new_alloc = [row[:] for row in allocation]
    new_alloc[i] = [a + r for a, r in zip(new_alloc[i], request)]
    safety = is_safe(names, new_avail, maximum, new_alloc)
    if safety.safe:
        return RequestResult(True, "Granted: resulting state is safe", safety)
    return RequestResult(False, "Denied: granting would leave the system in an UNSAFE state", safety)


@dataclass
class DetectResult:
    deadlocked: list
    finished_order: list
    steps: list


def detect_deadlock(names, available, allocation, request):
    """Detection algorithm. A process holding nothing cannot be part of a deadlock."""
    work = list(available)
    finished = [not any(row) for row in allocation]
    order = [n for n, f in zip(names, finished) if f]
    steps = [f"Start: Work = {work}; processes holding nothing are finished: {order}"]
    progress = True
    while progress:
        progress = False
        for i, name in enumerate(names):
            if not finished[i] and all(r <= w for r, w in zip(request[i], work)):
                work = [w + a for w, a in zip(work, allocation[i])]
                finished[i] = True
                order.append(name)
                steps.append(f"{name}: Request {request[i]} can be met -> Work = {work}")
                progress = True
    dead = [n for n, f in zip(names, finished) if not f]
    steps.append("Deadlocked processes: " + (", ".join(dead) if dead else "none"))
    log.info("deadlock: detection -> %s", dead or "no deadlock")
    return DetectResult(dead, order, steps)