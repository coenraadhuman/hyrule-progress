"""A results file as Markdown tables, for docs/benchmarks.md."""

import json
from collections.abc import Callable
from pathlib import Path

Row = tuple[str, Callable[[dict], object]]
PHASES = ('tiles', 'map data', 'quests', 'outfits')
MEMORY = '{idle} / {after_pages} / {peak_under_load}'


def _load(r: dict, name: str, conc: str) -> str:
    x = r['load'][name][conc]
    return f'{x["rps"]}/s, p50 {x["p50_ms"]} ms, p99 {x["p99_ms"]} ms'


def _frames(r: dict, suffix: str) -> str:
    f = r['page'].get('frames')
    return f'{f["drag_fps" + suffix]} / {f["zoom_fps" + suffix]}' if f else ''


def _phase_s(phases: list, name: str) -> object:
    """How long a setup phase took: from its start to the next phase's."""
    starts = [at for at, _ in phases]
    i = next((i for i, (_, phase) in enumerate(phases) if phase == name), None)
    return '' if i is None or i + 1 >= len(phases) else round(starts[i + 1] - starts[i], 1)


SETUP_ROWS: list[Row] = [
    ('Full setup (s)', lambda r: r['seconds']),
    *((f'{phase.capitalize()} (s)', lambda r, phase=phase: _phase_s(r['phases'], phase)) for phase in PHASES),
]
SERVE_ROWS: list[Row] = [
    ('Start until it answers (ms)', lambda r: r['startup']['ping_ms']),
    ('Start until the latest save is read (ms)', lambda r: r['startup']['first_progress_ms']),
    ('Page: open until loaded (ms)', lambda r: r['page']['settled_ms']),
    ('Page: zoom in and pan until the tiles are in (ms)', lambda r: r['page']['move_ms']),
    ('Page: reload with a warm cache (ms)', lambda r: r['page']['warm_reload_ms']),
    ('Page: requests, KB', lambda r: f'{r["page"]["requests"]}, {r["page"]["kb"]}'),
    ('Map frames a second, Show all: drag / zoom', lambda r: _frames(r, '')),
    ('Same, CPU slowed 4 times: drag / zoom', lambda r: _frames(r, '_slow_cpu')),
    *(
        (f'{name}, {label}', lambda r, name=name, conc=conc: _load(r, name, conc))
        for name in ('tiles', '/api/progress', '/api/slots', '/api/setup', 'page (/)', 'app.js')
        for conc, label in (('c1', 'one at a time'), ('c16', '16 at once'))
    ),
    ('New save: read and matched (ms)', lambda r: r['refresh']['after_save_ms']),
    ('Progress from the cache (ms)', lambda r: r['refresh']['cached_ms']),
    (
        'Memory idle / after the page / under load (MB)',
        lambda r: '{idle} / {after_pages} / {peak_under_load}'.format(**r['memory_mb']),
    ),
]


def table(results: dict, rows: list[Row]) -> str:
    names = list(results)
    lines = ['| | ' + ' | '.join(names) + ' |', '|---' * (len(names) + 1) + '|']
    lines += ['| ' + label + ' | ' + ' | '.join(str(f(results[n])) for n in names) + ' |' for label, f in rows]
    return '\n'.join(lines)


def markdown(path: Path) -> str:
    data = json.loads(path.read_text(encoding='utf-8'))
    parts = [
        table(data[kind], rows) for kind, rows in (('setup', SETUP_ROWS), ('serving', SERVE_ROWS)) if data.get(kind)
    ]
    return '\n\n'.join(parts)
