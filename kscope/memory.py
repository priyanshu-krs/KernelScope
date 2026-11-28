"""Module 2 - Memory management.

Part A: page replacement (FIFO, LRU, Optimal, Clock) and Belady's anomaly.
Part B: contiguous allocation (first-fit, best-fit, worst-fit) and fragmentation.
"""
from collections import deque
from dataclasses import dataclass

from .utils import ValidationError, log, require_int


@dataclass
class PageResult:
    algorithm: str
    frames: int
    faults: int
    hits: int
    steps: list          # [(page, frame_snapshot, is_fault)]

    @property
    def fault_rate(self):
        total = self.faults + self.hits
        return self.faults / total if total else 0.0

    @property
    def hit_ratio(self):
        return 1.0 - self.fault_rate


def _check(refs, frames):
    if not refs:
        raise ValidationError("Reference string is empty")
    return require_int(frames, "frame count", minimum=1, maximum=1000)


# ------------------------------------------------------------ page replacement
def fifo(refs, frames):
    frames = _check(refs, frames)
    queue, resident, steps, faults = deque(), set(), [], 0
    for page in refs:
        fault = page not in resident
        if fault:
            faults += 1
            if len(queue) == frames:
                resident.discard(queue.popleft())
            queue.append(page)
            resident.add(page)
        steps.append((page, list(queue), fault))
    return PageResult("FIFO", frames, faults, len(refs) - faults, steps)


def lru(refs, frames):
    frames = _check(refs, frames)
    recent, steps, faults = [], [], 0          # least recently used at index 0
    for page in refs:
        fault = page not in recent
        if fault:
            faults += 1
            if len(recent) == frames:
                recent.pop(0)
        else:
            recent.remove(page)
        recent.append(page)
        steps.append((page, list(recent), fault))
    return PageResult("LRU", frames, faults, len(refs) - faults, steps)


def optimal(refs, frames):
    """Belady's OPT: evict the page whose next use is farthest in the future."""
    frames = _check(refs, frames)
    memory, steps, faults = [], [], 0
    for i, page in enumerate(refs):
        fault = page not in memory
        if fault:
            faults += 1
            if len(memory) == frames:
                def next_use(p):
                    try:
                        return refs.index(p, i + 1)
                    except ValueError:
                        return float("inf")
                memory.remove(max(memory, key=next_use))
            memory.append(page)
        steps.append((page, list(memory), fault))
    return PageResult("OPT", frames, faults, len(refs) - faults, steps)


def clock(refs, frames):
    """Second-chance (Clock): FIFO that skips pages whose reference bit is set."""
    frames = _check(refs, frames)
    slots, ref_bit, hand, steps, faults = [None] * frames, [False] * frames, 0, [], 0
    for page in refs:
        if page in slots:
            ref_bit[slots.index(page)] = True
            fault = False
        else:
            fault = True
            faults += 1
            while slots[hand] is not None and ref_bit[hand]:
                ref_bit[hand] = False
                hand = (hand + 1) % frames
            slots[hand], ref_bit[hand] = page, True
            hand = (hand + 1) % frames
        steps.append((page, [s for s in slots if s is not None], fault))
    return PageResult("Clock", frames, faults, len(refs) - faults, steps)


PAGE_ALGORITHMS = {"fifo": fifo, "lru": lru, "opt": optimal, "clock": clock}


def run_page_all(refs, frames):
    results = [f(refs, frames) for f in PAGE_ALGORITHMS.values()]
    log.info("memory: page replacement, %d refs, %d frames", len(refs), frames)
    return results


def run_page_one(name, refs, frames):
    name = name.lower()
    if name not in PAGE_ALGORITHMS:
        raise ValidationError(f"Unknown algorithm '{name}'. Choose from: {', '.join(PAGE_ALGORITHMS)}")
    return PAGE_ALGORITHMS[name](refs, frames)


def fault_curve(refs, max_frames=8):
    """Faults for every algorithm at 1..max_frames frames (used for charts)."""
    max_frames = require_int(max_frames, "max frames", minimum=1, maximum=100)
    return {name: [f(refs, n).faults for n in range(1, max_frames + 1)]
            for name, f in PAGE_ALGORITHMS.items()}


def detect_belady(refs, max_frames=8):
    """Return (frames_a, frames_b, faults_a, faults_b) where FIFO gets worse with MORE
    frames, or None if the anomaly does not occur on this string."""
    curve = fault_curve(refs, max_frames)["fifo"]
    for n in range(1, len(curve)):
        if curve[n] > curve[n - 1]:
            return n, n + 1, curve[n - 1], curve[n]
    return None


# --------------------------------------------------------- contiguous allocation
@dataclass
class AllocResult:
    strategy: str
    placements: list      # [(request_size, block_index or None)]
    holes: list           # remaining free block sizes
    failed: list          # request sizes that could not be placed

    @property
    def external_fragmentation(self):
        """Percent of free memory NOT in the largest hole (0 when one hole or none)."""
        total = sum(self.holes)
        return 100.0 * (1 - max(self.holes) / total) if total else 0.0


def allocate(strategy, blocks, requests):
    strategy = strategy.lower()
    if strategy not in ("first", "best", "worst"):
        raise ValidationError("strategy must be first, best or worst")
    holes = list(blocks)
    placements, failed = [], []
    for size in requests:
        candidates = [i for i, h in enumerate(holes) if h >= size]
        if not candidates:
            placements.append((size, None))
            failed.append(size)
            continue
        if strategy == "first":
            idx = candidates[0]
        elif strategy == "best":
            idx = min(candidates, key=lambda i: holes[i])
        else:
            idx = max(candidates, key=lambda i: holes[i])
        holes[idx] -= size
        placements.append((size, idx))
    log.info("memory: %s-fit, %d requests, %d failed", strategy, len(requests), len(failed))
    return AllocResult(f"{strategy.capitalize()}-fit", placements, holes, failed)


def allocate_all(blocks, requests):
    return [allocate(s, blocks, requests) for s in ("first", "best", "worst")]