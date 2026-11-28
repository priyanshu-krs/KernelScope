# KernelScope

OS concepts simulator: CPU scheduling, page replacement, memory allocation, deadlock handling, disk scheduling.

## Setup
    python3 -m venv ~/kscope-venv
    source ~/kscope-venv/bin/activate
    pip install matplotlib

## Run
    python main.py
    python main.py schedule --file data/scheduling/textbook_4proc.csv --detail
    python main.py analyze
    python main.py screenshots

## Layout
- kscope/: source code
- data/: input datasets
- outputs/: charts, tables, screenshots, traces
- tests/: python -m unittest discover tests
# KernelScope
# KernelScope
# KernelScope
