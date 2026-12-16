"""Serving benchmark of an app that is set up: startup, the page, requests under load, reading a new save and
memory. Load comes from oha (https://github.com/hatoo/oha)."""

import json
import os
import statistics
import subprocess
import threading
import time
from pathlib import Path

import psutil

from . import page
from .targets import Bench, Target, get, latest_slot, show_game, start, stop, wait_up

STARTS = 5
PAGE_RUNS = 5
LATENCY_RUN, LOAD_RUN = '5s', '10s'  # oha durations: one request at a time, then CONCURRENCY at once
CONCURRENCY = 16  # the PC page, a phone or two and the tiles one map move asks for, at once
SETTLE_S = 2  # after startup, before measuring memory and the page
SAVES = 10  # times a save is written for the refresh measurement
SAMPLE_S = 0.1


def ms(seconds: float) -> int:
    return round(seconds * 1000)


def rss_mb(pid: int) -> float:
    """The resident memory of the app and the processes it started."""
    try:
        root = psutil.Process(pid)
        return round(sum(p.memory_info().rss for p in [root, *root.children(recursive=True)]) / 2**20, 1)
    except psutil.NoSuchProcess:
        return 0.0


class PeakMemory(threading.Thread):
    def __init__(self, pid: int):
        super().__init__(daemon=True)
        self.pid, self.peak, self.running = pid, 0.0, True

    def run(self) -> None:
        while self.running:
            self.peak = max(self.peak, rss_mb(self.pid))
            time.sleep(SAMPLE_S)


def startup(t: Target, bench: Bench) -> dict:
    """Medians of STARTS starts: until it answers, and until it has read the latest save."""
    ping, ready = [], []
    for _ in range(STARTS):
        t0 = time.perf_counter()
        p = start(t, bench.results)
        try:
            wait_up(t)
            ping.append(time.perf_counter() - t0)
            wait_up(t, '/api/progress?slot=' + latest_slot(t))
            ready.append(time.perf_counter() - t0)
        finally:
            stop(p)
    return {'ping_ms': ms(statistics.median(ping)), 'first_progress_ms': ms(statistics.median(ready))}


def oha(bench: Bench, target: str, concurrency: int, duration: str) -> dict:
    """`target` is a URL, or @file for a file of URLs (every tile)."""
    args = [str(bench.oha), '--no-tui', '--output-format', 'json', '-z', duration, '-c', str(concurrency)]
    args += ['--urls-from-file', target[1:]] if target.startswith('@') else [target]
    r = json.loads(subprocess.run(args, capture_output=True, text=True, check=True).stdout)
    pct = r['latencyPercentiles']
    errors = {k: v for k, v in (r.get('errorDistribution') or {}).items() if k != 'aborted due to deadline'}
    return {
        'rps': round(r['summary']['requestsPerSec']),
        'p50_ms': round(pct['p50'] * 1000, 2),
        'p99_ms': round(pct['p99'] * 1000, 2),
        'codes': r.get('statusCodeDistribution', {}),
        'errors': errors,  # (requests still open when the run's time is up are cut off: not errors)
    }


def tile_list(t: Target, bench: Bench) -> str:
    files = sorted(f.relative_to(t.tiles).as_posix() for f in t.tiles.rglob('*.webp'))
    out = bench.results / f'{t.file_name}.tiles.txt'
    out.write_text(''.join(f'{t.url}{t.tiles_url}{f}\n' for f in files))
    return '@' + str(out)


def load(t: Target, bench: Bench, slot: str) -> dict:
    targets = {
        'page (/)': t.url + '/',
        'app.js': t.url + '/app.js',
        '/api/progress': f'{t.url}/api/progress?slot={slot}',
        '/api/slots': t.url + '/api/slots',
        '/api/setup': t.url + '/api/setup',
        'tiles': tile_list(t, bench),
    }
    return {
        name: {'c1': oha(bench, url, 1, LATENCY_RUN), f'c{CONCURRENCY}': oha(bench, url, CONCURRENCY, LOAD_RUN)}
        for name, url in targets.items()
    }


def refresh(t: Target, slot: str) -> dict:
    """The game writes a save: the next /api/progress reads and matches it again (each app caches per mtime)."""
    save, url = Path(t.save_file.format(slot=slot)), '/api/progress?slot=' + slot
    fresh, cached = [], []
    for _ in range(SAVES):
        os.utime(save)  # a new mtime, as the game's save gives it, without changing the save
        for times in (fresh, cached):
            t0 = time.perf_counter()
            get(t, url)
            times.append(time.perf_counter() - t0)
    return {'after_save_ms': ms(statistics.median(fresh)), 'cached_ms': round(statistics.median(cached) * 1000, 2)}


def _running(t: Target, bench: Bench, pid: int) -> dict:
    slot = latest_slot(t)
    wait_up(t, '/api/progress?slot=' + slot)
    time.sleep(SETTLE_S)
    memory = {'idle': rss_mb(pid)}
    res = {'page': page.measure(t.url + '/', PAGE_RUNS, bench.cdn)}
    memory['after_pages'] = rss_mb(pid)
    peak = PeakMemory(pid)
    peak.start()
    res['load'] = load(t, bench, slot)
    peak.running = False
    memory['peak_under_load'] = peak.peak
    return res | {'memory_mb': memory, 'refresh': refresh(t, slot)}


def measure(t: Target, bench: Bench) -> dict:
    show_game(t, bench.results)
    res = {'startup': startup(t, bench)}
    p = start(t, bench.results)
    try:
        wait_up(t)
        return res | _running(t, bench, p.pid)
    finally:
        stop(p)
