"""The apps a benchmark runs, read from a JSON file you write for your machine, and starting, stopping and asking
them things. See docs/benchmarks.md for the file and how to run it."""

import json
import os
import signal
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

UP_LIMIT_S = 60  # an app that has not answered by then has failed to start
STOP_WAIT_S = 10  # after SIGTERM, then SIGKILL


@dataclass(frozen=True)
class Target:
    """One app showing one game: how to start it, where its install, saves and tiles are."""

    name: str  # 'botw-progress', 'hyrule-progress:totk'
    folder: Path  # the app's own folder (its data folder when run from source)
    cmd: tuple[str, ...]
    port: int
    header: str  # the request header its POSTs must carry
    game: str  # 'botw' or 'totk'
    install: Path
    save_file: str  # the save a slot keeps its progress in, with {slot} for the slot number
    tiles: Path  # the built map tiles
    tiles_url: str  # the URL path they are served at
    save_dir: Path | None = None  # passed as --save-dir
    shows_games: bool = False  # Hyrule Progress: one app, the game shown kept in its config

    @property
    def url(self) -> str:
        return f'http://127.0.0.1:{self.port}'

    @property
    def file_name(self) -> str:
        return self.name.replace(':', '_')


@dataclass(frozen=True)
class Bench:
    """The whole configuration: the targets, where results go, the load tool and a local copy of the CDN files."""

    targets: dict[str, Target]
    results: Path
    oha: Path
    cdn: Path | None = None
    env: dict = field(default_factory=dict)  # extra environment for the browser (LD_LIBRARY_PATH, ...)


def _path(base: Path, value: str) -> Path:
    """A path from the config: relative ones are relative to the config file. Not resolved: that would follow a
    venv's python link to the system's Python, which then starts without the venv's packages."""
    return Path(os.path.normpath(base / value))


def _maybe(base: Path, value: str | None) -> Path | None:
    return _path(base, value) if value else None


def _target(base: Path, raw: dict) -> Target:
    paths = {key: _path(base, raw[key]) for key in ('folder', 'install', 'tiles')}
    cmd = tuple(str(_path(base, part)) if '/' in part else part for part in raw['cmd'])
    plain = {key: raw[key] for key in ('name', 'port', 'header', 'game', 'tiles_url', 'save_file')}
    plain['save_file'] = str(base / raw['save_file'])
    extra = {'save_dir': _maybe(base, raw.get('save_dir')), 'shows_games': raw.get('shows_games', False)}
    return Target(**plain, **paths, **extra, cmd=cmd)


def load(config: Path) -> Bench:
    raw = json.loads(config.read_text(encoding='utf-8'))
    base = config.resolve().parent
    targets = {t['name']: _target(base, t) for t in raw['targets']}
    results, oha, cdn = _path(base, raw['results']), _path(base, raw['oha']), _maybe(base, raw.get('cdn'))
    return Bench(targets, results, oha, cdn, raw.get('env', {}))


def get(t: Target, path: str, timeout: float = 30) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(t.url + path, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def get_json(t: Target, path: str) -> dict:
    return json.loads(get(t, path)[1])


def post(t: Target, path: str, body: dict) -> dict:
    headers = {t.header: '1', 'Content-Type': 'application/json'}
    req = urllib.request.Request(t.url + path, json.dumps(body).encode(), headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def start(t: Target, results: Path, save_dir: bool = True) -> subprocess.Popen:
    """Start the app without a window; its output goes to <results>/<target>.log."""
    args = [*t.cmd, '--no-browser', '--port', str(t.port)]
    if save_dir and t.save_dir:
        args += ['--save-dir', str(t.save_dir)]
    results.mkdir(parents=True, exist_ok=True)
    log = (results / f'{t.file_name}.log').open('a')
    env = {**os.environ, 'PYTHONUNBUFFERED': '1'}
    return subprocess.Popen(args, cwd=t.folder, stdout=log, stderr=subprocess.STDOUT, env=env, start_new_session=True)


def wait_up(t: Target, path: str = '/api/ping') -> float:
    """Seconds until `path` answers 200."""
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < UP_LIMIT_S:
        try:
            if get(t, path, timeout=2)[0] == 200:
                return time.perf_counter() - t0
        except OSError:
            pass  # not listening yet
        time.sleep(0.01)
    raise TimeoutError(f'{t.name}: {path} did not answer in {UP_LIMIT_S} s')


def stop(p: subprocess.Popen) -> None:
    """Stop the app and everything it started (its process group)."""
    try:
        os.killpg(p.pid, signal.SIGTERM)
        p.wait(STOP_WAIT_S)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
    except ProcessLookupError:
        pass


def show_game(t: Target, results: Path) -> None:
    """Hyrule Progress shows one game at a time: make it the one under test (it stays in its config)."""
    if not t.shows_games:
        return
    p = start(t, results)
    try:
        wait_up(t)
        post(t, '/api/games/show', {'id': t.game})
    finally:
        stop(p)


def latest_slot(t: Target) -> str:
    return str(get_json(t, '/api/slots').get('latest', 0))
