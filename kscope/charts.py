from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def _g(obj, names, default=None):
    for n in names:
        if isinstance(obj, dict) and n in obj:
            return obj[n]
        if hasattr(obj, n):
            return getattr(obj, n)
    return default

def _save(fig, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)

def _safe(fn):
    def wrap(*a, **k):
        try:
            return fn(*a, **k)
        except Exception as e:
            plt.close("all")
            print("[charts] %s skipped: %s: %s" % (fn.__name__, type(e).__name__, e))
    wrap.__name__ = fn.__name__
    return wrap

@_safe
def plot_sched_comparison(results, name, path):
    metrics = [("Avg waiting", ["avg_waiting", "avg_wait", "avg_waiting_time"]),
               ("Avg turnaround", ["avg_turnaround", "avg_tat", "avg_turnaround_time"]),
               ("Avg response", ["avg_response", "avg_resp", "avg_response_time"])]
    algos = [_g(r, ["algorithm", "name"], "?") for r in results]
    shown = [(l, [_g(r, c, None) for r in results]) for l, c in metrics]
    shown = [(l, v) for l, v in shown if all(x is not None for x in v)]
    fig, ax = plt.subplots(figsize=(9, 5))
    w = 0.8 / max(len(shown), 1)
    for i, (label, vals) in enumerate(shown):
        ax.bar([x + i * w for x in range(len(algos))], vals, w, label=label)
    ax.set_xticks([x + w * (len(shown) - 1) / 2 for x in range(len(algos))])
    ax.set_xticklabels(algos, rotation=20)
    ax.set_ylabel("Time units")
    ax.set_title("Scheduling comparison - " + str(name))
    ax.legend()
    _save(fig, path)

@_safe
def plot_gantt(results, name, path):
    fig, axes = plt.subplots(len(results), 1, figsize=(10, 1.6 * len(results) + 1), sharex=True)
    if len(results) == 1:
        axes = [axes]
    cmap = plt.get_cmap("tab20")
    for ax, r in zip(axes, results):
        for seg in _g(r, ["gantt"], []):
            if isinstance(seg, dict):
                pid, s, e = seg.get("pid"), seg.get("start"), seg.get("end")
            else:
                pid, s, e = seg[0], seg[1], seg[2]
            ax.barh(0, e - s, left=s, color=cmap(hash(str(pid)) % 20), edgecolor="black")
            ax.text((s + e) / 2, 0, str(pid), ha="center", va="center", fontsize=8)
        ax.set_yticks([])
        ax.set_ylabel(_g(r, ["algorithm", "name"], "?"), rotation=0, ha="right", va="center")
    axes[-1].set_xlabel("Time")
    axes[0].set_title("Gantt charts - " + str(name))
    _save(fig, path)

@_safe
def plot_fault_curve(curve, name, path):
    fig, ax = plt.subplots(figsize=(8, 5))
    items = curve.items() if isinstance(curve, dict) else curve
    for algo, data in items:
        if isinstance(data, dict):
            xs = sorted(data); ys = [data[x] for x in xs]
        elif data and isinstance(data[0], (tuple, list)):
            xs = [p[0] for p in data]; ys = [p[1] for p in data]
        else:
            ys = list(data); xs = list(range(1, len(ys) + 1))
        ax.plot(xs, ys, marker="o", label=str(algo))
    ax.set_xlabel("Frames")
    ax.set_ylabel("Page faults")
    ax.set_title("Page faults vs frames - " + str(name))
    ax.grid(alpha=0.3)
    ax.legend()
    _save(fig, path)

@_safe
def plot_fragmentation(allocs, name, path):
    if isinstance(allocs, dict):
        items = list(allocs.items())
    else:
        items = [(_g(a, ["algorithm", "name"], str(i)), a) for i, a in enumerate(allocs)]
    labels, vals = [], []
    for label, a in items:
        v = _g(a, ["external_fragmentation", "external_frag", "fragmentation", "total_fragmentation",
                   "internal_fragmentation", "wasted", "unused"], None)
        if v is None and isinstance(a, (int, float)):
            v = a
        if v is None:
            continue
        labels.append(str(label)); vals.append(v)
    if not vals:
        raise ValueError("no numeric fragmentation field found")
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(labels, vals, color="tab:orange")
    ax.set_ylabel("Fragmentation")
    ax.set_title("Memory fit comparison - " + str(name))
    _save(fig, path)

@_safe
def plot_disk_movement(results, name, path):
    algos = [r.algorithm for r in results]
    vals = [r.total_movement for r in results]
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(algos, vals, color="tab:blue")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, str(v), ha="center", va="bottom")
    ax.set_ylabel("Total head movement (cylinders)")
    ax.set_title("Disk scheduling total movement - " + str(name))
    _save(fig, path)

@_safe
def plot_disk_paths(results, name, path):
    rows = (len(results) + 1) // 2
    fig, axes = plt.subplots(rows, 2, figsize=(11, 3.2 * rows), squeeze=False)
    for ax, r in zip(axes.flat, results):
        p = _g(r, ["path", "order", "seek_path", "served"], [])
        ax.plot(p, range(len(p)), marker="o", markersize=4)
        ax.invert_yaxis()
        ax.set_title("%s (%s)" % (r.algorithm, r.total_movement), fontsize=10)
        ax.set_xlabel("Cylinder")
        ax.grid(alpha=0.3)
    for ax in list(axes.flat)[len(results):]:
        ax.axis("off")
    fig.suptitle("Head paths - " + str(name))
    _save(fig, path)

@_safe
def render_terminal_png(text, path, title="$ kernelscope", **kwargs):
    lines = text.splitlines() or [""]
    w = max(8, min(16, max(len(l) for l in lines) * 0.095 + 1))
    h = max(2, len(lines) * 0.2 + 1)
    fig = plt.figure(figsize=(w, h), facecolor="#1e1e1e")
    fig.text(0.01, 1 - 0.4 / h, title, color="#9cdcfe", family="monospace", fontsize=9, va="top")
    fig.text(0.01, 1 - 0.8 / h, "\n".join(lines), color="#d4d4d4", family="monospace", fontsize=8, va="top")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130, facecolor=fig.get_facecolor())
    plt.close(fig)
