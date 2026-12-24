"""Benchmark Hyrule Progress against the apps it was made from (or against itself): setup time, serving, the page,
reading a new save and memory, on your own game files and saves. See docs/benchmarks.md.

    uv run --group tools python -m hyrule_bench setup   <config.json> <results name> <target>...
    uv run --group tools python -m hyrule_bench serving <config.json> <results name> <target>...
    uv run --group tools python -m hyrule_bench rebuild <config.json> <results name> <target>...  (Hyrule Progress)
    uv run --group tools python -m hyrule_bench report  <results.json>

Results go to <results>/<results name>.json (the config's `results` folder), each target added as it finishes.
"""

import json
import os
import platform
import sys
from pathlib import Path

import psutil

from . import rebuild_memory, report, serving, setup_time
from .targets import load

MEASURES = {'setup': setup_time.measure, 'serving': serving.measure, 'rebuild': rebuild_memory.measure}


CPUINFO = Path('/proc/cpuinfo')  # Linux: the processor's name (platform.processor() is often empty there)


def cpu_name() -> str:
    if CPUINFO.is_file():
        names = [
            line.split(':', 1)[1].strip() for line in CPUINFO.read_text().splitlines() if line.startswith('model name')
        ]
        if names:
            return names[0]
    return platform.processor() or platform.machine()


def machine() -> dict:
    """What the numbers were measured on (nothing that names the machine or its user)."""
    return {
        'cpu': cpu_name(),
        'cores': os.cpu_count(),
        'memory_gb': round(psutil.virtual_memory().total / 2**30),
        'os': f'{platform.system()} {platform.release()}',
        'python': platform.python_version(),
    }


def run(kind: str, config: Path, name: str, targets: list[str]) -> None:
    bench = load(config)
    os.environ.update(bench.env)  # the browser's libraries, when the system lacks them
    path = bench.results / f'{name}.json'
    data = json.loads(path.read_text()) if path.exists() else {'machine': machine()}
    for target in targets:
        data.setdefault(kind, {})[target] = MEASURES[kind](bench.targets[target], bench)
        path.write_text(json.dumps(data, indent=2))
        print(target, 'done', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'report':
        print(report.markdown(Path(sys.argv[2])))
    else:
        run(sys.argv[1], Path(sys.argv[2]), sys.argv[3], sys.argv[4:])
