"""Memory around a rebuild of a set-up Hyrule Progress (Settings, Rebuild; a language switch and the rebuild after an
update are the same job): idle, at the peak with the build's processes, and what is left once it has ended, the
app's own process apart. On a Steam Deck the app serves the map beside the game, so what stays after a rebuild is
what the game goes without."""

import time

import psutil

from .serving import SETTLE_S, PeakMemory, rss_mb
from .targets import Bench, Target, get_json, post, show_game, start, stop, wait_up

JOB_POLL_S = 1


def own_mb(pid: int) -> float:
    """The app's own process only, without what it started."""
    try:
        return round(psutil.Process(pid).memory_info().rss / 2**20, 1)
    except psutil.NoSuchProcess:
        return 0.0


def _rebuild(t: Target, pid: int) -> dict:
    peak = PeakMemory(pid)
    peak.start()
    t0 = time.perf_counter()
    post(t, '/api/setup/rebuild', {})
    while get_json(t, '/api/setup')['job']['running']:
        time.sleep(JOB_POLL_S)
    peak.running = False
    return {'seconds': round(time.perf_counter() - t0), 'peak_with_build_mb': peak.peak}


def measure(t: Target, bench: Bench) -> dict:
    show_game(t, bench.results)
    p = start(t, bench.results)
    try:
        wait_up(t)
        time.sleep(SETTLE_S)
        idle = {'idle_mb': rss_mb(p.pid), 'idle_own_mb': own_mb(p.pid)}
        rebuilt = _rebuild(t, p.pid)
        time.sleep(SETTLE_S)
        return idle | rebuilt | {'after_mb': rss_mb(p.pid), 'after_own_mb': own_mb(p.pid)}
    finally:
        stop(p)
