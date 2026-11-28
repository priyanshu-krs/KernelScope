<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,100:2c5364&height=180&section=header&text=KernelScope&fontSize=60&fontColor=ffffff&animation=fadeIn&desc=An%20Operating%20Systems%20Simulator&descAlignY=72" alt="KernelScope banner" />

### 🧠 Run it. Compare it. See it.

A command-line OS simulator that **runs, compares and visualises** the classic algorithms:
⚙️ CPU Scheduling · 🧩 Page Replacement · 💾 Memory Allocation · 🔒 Deadlock Handling · 💿 Disk Scheduling

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-Charts-11557c?logo=plotly&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-85%20passing-brightgreen?logo=checkmarx&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20WSL%20%7C%20Windows-lightgrey?logo=linux&logoColor=white)
![Status](https://img.shields.io/badge/Status-Complete-success)

<br>

<img src="https://skillicons.dev/icons?i=python,linux,bash,git,github,vscode" alt="tech stack" />

</div>

---

## 📖 About

KernelScope takes simple input files (CSV/JSON), runs **every algorithm** on them, and produces comparison tables, charts and a written analysis, so you can see *why* one algorithm beats another instead of only reading about it. 🚀

---

## 👥 Team

| 👤 Name | 🎓 Roll Number |
|---|---|
| **Priyanshu Kumar Singh** | 2401010174 |
| **Pooja** | 2401010136 |

🏫 **Programme:** B.Tech Computer Science and Engineering
📚 **B.tech CSE Core : ** Section C
📝 **Project:** Operating Systems course project

---

## ✨ Features

| | Module | Algorithms / checks |
|---|---|---|
| ⚙️ | **CPU scheduling** | FCFS, SJF, SRTF, Priority (non-preemptive), Priority (preemptive), Round Robin (configurable quantum) |
| 🧩 | **Page replacement** | FIFO, LRU, OPT, CLOCK, with a fault curve over 1 to N frames and a Belady's anomaly demo |
| 💾 | **Memory allocation** | First-fit, Best-fit, Worst-fit, with external fragmentation reporting |
| 🔒 | **Deadlock handling** | Banker's safety check, Banker's resource-request check, deadlock detection |
| 💿 | **Disk scheduling** | FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK |
| 📊 | **Analysis engine** | Runs everything on every dataset and writes tables, charts and a Markdown summary |
| 🛠️ | **Tooling** | Interactive menu, input validation with clean error messages, activity log, terminal-style PNG screenshots |

📏 **Scheduling metrics:** average waiting time, turnaround time, response time, CPU utilisation, throughput, context switches.
📏 **Disk metrics:** total head movement, average seek, service order.

---

## 📸 Sample output

### ⚙️ CPU scheduling (textbook 4-process example)

| Algorithm | Avg wait | Avg TAT | Avg resp | Ctx switches |
|---|---|---|---|---|
| FCFS | 8.75 | 15.25 | 8.75 | 3 |
| SJF | 7.75 | 14.25 | 7.75 | 3 |
| SRTF 🏆 | **6.50** | 13.00 | 4.25 | 4 |
| Priority | 7.75 | 14.25 | 7.75 | 3 |
| Priority-P 🏆 | **6.50** | 13.00 | 4.25 | 4 |
| RR (q=4) | 11.75 | 18.25 | 4.50 | 7 |

<p align="center">
  <img src="outputs/charts/sched_textbook_4proc_gantt.png" width="48%" alt="Gantt chart" />
  <img src="outputs/charts/sched_textbook_4proc_comparison.png" width="48%" alt="Scheduling comparison" />
</p>

### 💿 Disk scheduling (classic 8-request example, head at 53)

<p align="center">
  <img src="outputs/charts/disk_classic_8_movement.png" width="48%" alt="Disk head movement" />
  <img src="outputs/charts/disk_classic_8_paths.png" width="48%" alt="Disk head paths" />
</p>

### 🧩 Page faults vs. number of frames

<p align="center">
  <img src="outputs/charts/memory_locality_200_generated_faults.png" width="60%" alt="Page fault curve" />
</p>

### 💾 Memory fit comparison

<p align="center">
  <img src="outputs/charts/memory_fit_comparison.png" width="60%" alt="Memory fit comparison" />
</p>

### 🖥️ Terminal screenshots

<p align="center">
  <img src="outputs/screenshots/02_schedule.png" width="48%" alt="Schedule output" />
  <img src="outputs/screenshots/07_banker_safety.png" width="48%" alt="Banker's safety check" />
</p>
<p align="center">
  <img src="outputs/screenshots/10_disk.png" width="48%" alt="Disk scheduling output" />
  <img src="outputs/screenshots/12_analysis.png" width="48%" alt="Analysis output" />
</p>

📂 More screenshots are in [`outputs/screenshots/`](outputs/screenshots) and the full written analysis is in [`outputs/analysis_summary.md`](outputs/analysis_summary.md).

---

## 🚀 Getting started

### 📋 Requirements

- 🐍 Python 3.10 or newer
- 📈 `matplotlib` (for charts)

### 🔧 Installation

```bash
git clone https://github.com/priyanshu-krs/KernelScope.git
cd KernelScope

python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install matplotlib
```

### ▶️ Run

```bash
python main.py                  # interactive menu
python main.py -h               # list all commands
```

Common commands:

```bash
# Compare all scheduling algorithms on a dataset, with per-algorithm detail
python main.py schedule --file data/scheduling/textbook_4proc.csv --detail

# Run every module on every dataset: tables + charts + summary report
python main.py analyze

# Turn saved terminal traces into PNG screenshots
python main.py screenshots

# View the activity log
python main.py log
```

💡 Use `python main.py <command> -h` for the options of any command.

🎬 To record a full demo (traces and screenshots):

```bash
bash scripts/demo.sh
```

---

## 🗂️ Input formats

**⚙️ Scheduling** (`data/scheduling/*.csv`): header must contain `pid,arrival,burst`, with an optional `priority` column (lower number = higher priority).

```csv
pid,arrival,burst,priority
P1,0,8,3
P2,1,4,1
P3,2,9,4
P4,3,5,2
```

**💿 Disk, 💾 memory and 🔒 deadlock** (`data/disk`, `data/memory`, `data/deadlock`): JSON files. See the bundled examples such as `data/disk/classic_8.json` and `data/deadlock/banker_safe.json` for the exact structure.

⚠️ Invalid input (missing columns, duplicate PIDs, negative values, missing files) produces a clear `[ERROR]` message instead of a stack trace.

---

## 📦 Output

Running `python main.py analyze` generates:

```
outputs/
├── analysis_summary.md   # written observations per module
├── tables/               # CSV results for every dataset
├── charts/               # PNG charts (Gantt, comparisons, fault curves, disk paths)
├── traces/               # captured terminal sessions
└── screenshots/          # terminal-style PNGs of the traces
```

---

## 🏗️ Project structure

```
KernelScope/
├── main.py               # entry point (forwards to kscope.main)
├── kscope/
│   ├── main.py           # CLI and interactive menu
│   ├── scheduler.py      # CPU scheduling algorithms
│   ├── memory.py         # page replacement and contiguous allocation
│   ├── deadlock.py       # Banker's algorithm and deadlock detection
│   ├── disk.py           # disk scheduling algorithms
│   ├── analysis.py       # batch analysis engine and report builder
│   ├── charts.py         # matplotlib charts and screenshot renderer
│   └── utils.py          # validation, file loading, CSV/table helpers
├── data/                 # sample input datasets
├── scripts/              # demo.sh, sysinfo.sh, capture_workload.sh
├── tests/                # unit and CLI tests
└── outputs/              # generated results
```

---

## 🧪 Testing

```bash
python -m unittest discover tests
```

✅ The suite covers all five modules plus input validation and CLI behaviour (85 tests).

---

## 📝 Design notes

- 🔁 **C-SCAN / C-LOOK totals** depend on whether the return jump across the disk is counted as head movement. This is controlled by the `count_return` option.
- 💿 **SCAN vs. LOOK:** SCAN travels to the disk edge before reversing, LOOK reverses at the last request, so LOOK is never worse.
- 🔮 **OPT** page replacement looks at future references, so it is the theoretical lower bound and not implementable in a real OS.
- ⏱️ **SRTF** minimises average waiting time at the cost of extra context switches and possible starvation of long jobs.

---

<div align="center">

### 🙌 Thanks for checking out KernelScope!

Made with ❤️ by **Priyanshu Kumar Singh** and **Pooja**

⭐ Star this repo if you found it useful!

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:2c5364,100:0f2027&height=100&section=footer" alt="footer" />

</div>
