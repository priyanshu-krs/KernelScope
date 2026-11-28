"""Shared helpers: paths, logging, validation, file loaders, text tables, Bash bridge.

Every other module imports from here, which is what makes KernelScope one
integrated project instead of separate programs.
"""
import csv
import json
import logging
import random
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
LOG_DIR = ROOT / "logs"
OUT_DIR = ROOT / "outputs"
SCRIPT_DIR = ROOT / "scripts"


# ----------------------------------------------------------------- exceptions
class KernelScopeError(Exception):
    """Base class for every error we raise on purpose."""


class ValidationError(KernelScopeError):
    """Input data is missing, malformed or out of range."""


class BashError(KernelScopeError):
    """A Bash helper script failed or could not be run."""


# -------------------------------------------------------------------- logging
def get_logger(name="kscope"):
    """Return a logger that appends timestamped lines to logs/activity.log."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(LOG_DIR / "activity.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


log = get_logger()


# ----------------------------------------------------------------- validation
def require_int(value, name, minimum=None, maximum=None):
    """Convert value to int and check its range; raise ValidationError otherwise."""
    if isinstance(value, bool):
        raise ValidationError(f"{name} must be an integer, got {value!r}")
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationError(f"{name} must be an integer, got {value!r}") from None
    if minimum is not None and number < minimum:
        raise ValidationError(f"{name} must be >= {minimum}, got {number}")
    if maximum is not None and number > maximum:
        raise ValidationError(f"{name} must be <= {maximum}, got {number}")
    return number


def _check_file(path):
    path = Path(path)
    if not path.is_file():
        raise ValidationError(f"File not found: {path}")
    if path.stat().st_size == 0:
        raise ValidationError(f"File is empty: {path}")
    return path


# -------------------------------------------------------------------- loaders
def load_processes(path):
    """Read a scheduling CSV (pid,arrival,burst,priority) into Process objects."""
    from .scheduler import Process  # local import avoids a circular dependency

    path = _check_file(path)
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        needed = {"pid", "arrival", "burst"}
        if not reader.fieldnames or not needed.issubset(set(reader.fieldnames)):
            raise ValidationError(f"{path.name}: header must contain pid,arrival,burst[,priority]")
        procs, seen = [], set()
        for line_no, row in enumerate(reader, start=2):
            pid = (row.get("pid") or "").strip()
            if not pid:
                raise ValidationError(f"{path.name} line {line_no}: pid is empty")
            if pid in seen:
                raise ValidationError(f"{path.name} line {line_no}: duplicate pid {pid}")
            seen.add(pid)
            arrival = require_int(row.get("arrival"), f"{pid}.arrival", minimum=0)
            burst = require_int(row.get("burst"), f"{pid}.burst", minimum=1)
            priority = require_int(row.get("priority") or 0, f"{pid}.priority", minimum=0)
            procs.append(Process(pid, arrival, burst, priority))
    if not procs:
        raise ValidationError(f"{path.name}: no process rows found")
    if len(procs) > 1000:
        raise ValidationError(f"{path.name}: too many processes ({len(procs)} > 1000)")
    return procs


def load_page_refs(path):
    """Read a page reference string: integers separated by spaces/commas, '#' comments."""
    path = _check_file(path)
    refs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].replace(",", " ").strip()
        for token in line.split():
            refs.append(require_int(token, "page number", minimum=0))
    if not refs:
        raise ValidationError(f"{path.name}: no page numbers found")
    return refs


def load_json(path):
    path = _check_file(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"{path.name}: invalid JSON ({exc})") from None


def _matrix(data, key, rows, cols, path_name):
    matrix = data.get(key)
    if not isinstance(matrix, list) or len(matrix) != rows:
        raise ValidationError(f"{path_name}: '{key}' must have {rows} rows")
    out = []
    for r, row in enumerate(matrix):
        if not isinstance(row, list) or len(row) != cols:
            raise ValidationError(f"{path_name}: '{key}' row {r} must have {cols} columns")
        out.append([require_int(v, f"{key}[{r}]", minimum=0) for v in row])
    return out


def load_deadlock_state(path):
    """Load a resource-allocation snapshot used by Banker's and detection modules."""
    data = load_json(path)
    name = Path(path).name
    procs = data.get("processes")
    res = data.get("resources")
    if not procs or not res:
        raise ValidationError(f"{name}: 'processes' and 'resources' lists are required")
    n, m = len(procs), len(res)
    state = {
        "processes": [str(p) for p in procs],
        "resources": [str(r) for r in res],
        "available": [require_int(v, "available", minimum=0) for v in data.get("available", [])],
        "allocation": _matrix(data, "allocation", n, m, name),
        "max": None,
        "request": None,
    }
    if len(state["available"]) != m:
        raise ValidationError(f"{name}: 'available' must have {m} values")
    if "max" in data:
        state["max"] = _matrix(data, "max", n, m, name)
        for i in range(n):
            for j in range(m):
                if state["allocation"][i][j] > state["max"][i][j]:
                    raise ValidationError(
                        f"{name}: {state['processes'][i]} holds more of {state['resources'][j]} than its max")
    if "request" in data:
        state["request"] = _matrix(data, "request", n, m, name)
    if state["max"] is None and state["request"] is None:
        raise ValidationError(f"{name}: need a 'max' matrix (Banker's) or a 'request' matrix (detection)")
    return state


def load_partitions(path):
    data = load_json(path)
    blocks = data.get("blocks")
    requests = data.get("requests")
    if not isinstance(blocks, list) or not blocks or not isinstance(requests, list) or not requests:
        raise ValidationError(f"{Path(path).name}: 'blocks' and 'requests' must be non-empty lists")
    return ([require_int(b, "block size", minimum=1) for b in blocks],
            [require_int(r, "request size", minimum=1) for r in requests])


def load_disk(path):
    data = load_json(path)
    name = Path(path).name
    cylinders = require_int(data.get("cylinders"), "cylinders", minimum=2)
    head = require_int(data.get("head"), "head", minimum=0, maximum=cylinders - 1)
    direction = str(data.get("direction", "up")).lower()
    if direction not in ("up", "down"):
        raise ValidationError(f"{name}: direction must be 'up' or 'down'")
    reqs = data.get("requests")
    if not isinstance(reqs, list) or not reqs:
        raise ValidationError(f"{name}: 'requests' must be a non-empty list")
    reqs = [require_int(r, "request", minimum=0, maximum=cylinders - 1) for r in reqs]
    return reqs, head, cylinders, direction


# ------------------------------------------------------------------ generators
def generate_locality_refs(length=200, pages=12, seed=42):
    """Synthetic reference string with locality: the program stays in a small
    working set of pages and occasionally jumps to a new region."""
    length = require_int(length, "length", minimum=1, maximum=100000)
    pages = require_int(pages, "pages", minimum=2, maximum=1000)
    rng = random.Random(seed)
    refs, base = [], 0
    while len(refs) < length:
        if rng.random() < 0.08:
            base = rng.randrange(pages)
        refs.append((base + rng.choice([0, 0, 0, 1, 1, 2])) % pages)
    return refs


# ----------------------------------------------------------------- text output
def fmt_table(headers, rows):
    """Plain-text table with aligned columns (used in terminal and reports)."""
    cells = [[str(c) for c in row] for row in rows]
    widths = [max(len(str(h)), *(len(r[i]) for r in cells)) if cells else len(str(h))
              for i, h in enumerate(headers)]
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    def render(vals):
        return "| " + " | ".join(str(v).ljust(w) for v, w in zip(vals, widths)) + " |"
    out = [line, render(headers), line]
    out += [render(r) for r in cells]
    out.append(line)
    return "\n".join(out)


def to_markdown(headers, rows):
    out = ["| " + " | ".join(map(str, headers)) + " |",
           "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    return "\n".join(out)


def write_csv(path, headers, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        writer.writerows(rows)


# ------------------------------------------------------------------ Bash bridge
def run_script(name, *args, timeout=20):
    """Run scripts/<name> with Bash and return its stdout.

    This is the Python-to-Bash integration point. Failures become BashError
    so the caller can report them without crashing the program.
    """
    script = SCRIPT_DIR / name
    if not script.is_file():
        raise BashError(f"Script not found: {script}")
    log.info("bash: %s %s", name, " ".join(map(str, args)))
    try:
        done = subprocess.run(["bash", str(script), *map(str, args)],
                              capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        raise BashError(f"{name} timed out after {timeout}s") from None
    except OSError as exc:
        raise BashError(f"Could not start bash: {exc}") from None
    if done.returncode != 0:
        raise BashError(f"{name} exited with {done.returncode}: {done.stderr.strip() or 'no message'}")
    return done.stdout