"""Module 4 - Disk (storage) scheduling.

FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK.
Total head movement is the sum of |difference| along the full head path,
including trips to the disk edge. Return jumps of C-SCAN / C-LOOK are
counted by default (count_return=True); pass False to exclude them.
"""
from dataclasses import dataclass

from .utils import ValidationError, log


@dataclass
class DiskResult:
    algorithm: str
    served: list          # order in which requests were serviced
    path: list            # every cylinder the head visits (incl. start and edges)
    total_movement: int
    avg_seek: float


def _movement(path):
    return sum(abs(a - b) for a, b in zip(path, path[1:]))


def _make(name, requests, head, path, served, jump=0, count_return=True):
    total = _movement([head] + path) - (0 if count_return else jump)
    return DiskResult(name, served, [head] + path, total, total / len(requests))


def fcfs(requests, head, cylinders, direction="up", count_return=True):
    return _make("FCFS", requests, head, list(requests), list(requests))


def sstf(requests, head, cylinders, direction="up", count_return=True):
    pending, pos, order = list(requests), head, []
    while pending:
        nxt = min(pending, key=lambda r: abs(r - pos))
        pending.remove(nxt)
        order.append(nxt)
        pos = nxt
    return _make("SSTF", requests, head, order, order)


def _split(requests, head):
    lower = sorted(r for r in requests if r < head)
    upper = sorted(r for r in requests if r >= head)
    return lower, upper


def scan(requests, head, cylinders, direction="up", count_return=True):
    lower, upper = _split(requests, head)
    if direction == "up":
        served = upper + lower[::-1]
        path = upper + [cylinders - 1] + lower[::-1]
    else:
        served = lower[::-1] + upper
        path = lower[::-1] + [0] + upper
    return _make("SCAN", requests, head, path, served)


def cscan(requests, head, cylinders, direction="up", count_return=True):
    lower, upper = _split(requests, head)
    if direction == "up":
        path = upper + [cylinders - 1, 0] + lower
        served, jump = upper + lower, cylinders - 1
    else:
        path = lower[::-1] + [0, cylinders - 1] + upper[::-1]
        served, jump = lower[::-1] + upper[::-1], cylinders - 1
    return _make("C-SCAN", requests, head, path, served, jump, count_return)


def look(requests, head, cylinders, direction="up", count_return=True):
    lower, upper = _split(requests, head)
    served = upper + lower[::-1] if direction == "up" else lower[::-1] + upper
    return _make("LOOK", requests, head, served, served)


def clook(requests, head, cylinders, direction="up", count_return=True):
    lower, upper = _split(requests, head)
    if direction == "up":
        served = upper + lower
        jump = abs(upper[-1] - lower[0]) if upper and lower else 0
    else:
        served = lower[::-1] + upper[::-1]
        jump = abs(lower[0] - upper[-1]) if upper and lower else 0
    return _make("C-LOOK", requests, head, served, served, jump, count_return)


DISK_ALGORITHMS = {"fcfs": fcfs, "sstf": sstf, "scan": scan,
                   "cscan": cscan, "look": look, "clook": clook}


def run_disk_all(requests, head, cylinders, direction="up", count_return=True):
    results = [f(requests, head, cylinders, direction, count_return) for f in DISK_ALGORITHMS.values()]
    log.info("disk: %d requests, head=%d, dir=%s", len(requests), head, direction)
    return results


def run_disk_one(name, requests, head, cylinders, direction="up", count_return=True):
    name = name.lower().replace("-", "")
    if name not in DISK_ALGORITHMS:
        raise ValidationError(f"Unknown algorithm '{name}'. Choose from: {', '.join(DISK_ALGORITHMS)}")
    return DISK_ALGORITHMS[name](requests, head, cylinders, direction, count_return)