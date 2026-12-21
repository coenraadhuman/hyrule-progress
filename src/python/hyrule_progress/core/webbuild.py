"""Running from source, the page is built from src/web by bun (`bun run build:web`) into core/web, which isn't
committed. Before the app starts, it builds the page again if what it is built from changed (the page's source,
package.json, bun.lock, tsconfig.json), so `uv run hyrule-progress` always serves the page as written. The packaged
app has the page built in and builds nothing."""

import logging
import os
import shutil
import subprocess
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from .paths import FROZEN, ROOT, WEB

log = logging.getLogger(__name__)

SOURCES = ('src/web', 'package.json', 'bun.lock', 'tsconfig.json')  # what the page is built from, in the repository
BUN_SITE = 'https://bun.sh'
Runner = Callable[[list[str], Path], int]  # (command, folder) -> exit code


class PageBuildError(RuntimeError):
    """The page couldn't be built: why, and what to do."""


def _run(args: list[str], cwd: Path) -> int:
    """Run bun (args[0]) with its own folder first on the PATH: `bun run` starts a package.json script through a
    shell, which looks bun up on the PATH again, and bun may only be where its installer put it."""
    path = os.pathsep.join((str(Path(args[0]).parent), os.environ.get('PATH', '')))
    return subprocess.run(args, cwd=cwd, check=False, env={**os.environ, 'PATH': path}).returncode


@dataclass(frozen=True)
class Bun:
    """bun, and how to run it (a test passes a fake)."""

    exe: str
    run: Runner = _run

    def __call__(self, root: Path, *args: str) -> None:
        if self.run([self.exe, *args], root) != 0:
            raise PageBuildError(f'bun {" ".join(args)} failed (its output is above)')


def _newest_change(paths: Iterable[Path]) -> float:
    files = (f for path in paths for f in ([path] if path.is_file() else path.rglob('*')) if f.is_file())
    return max((f.stat().st_mtime for f in files), default=0.0)


def needs_build(root: Path, marker: Path) -> bool:
    """Whether the page (`marker`: its index.html, the build's last file) is older than what it is built from."""
    return not marker.is_file() or _newest_change(root / s for s in SOURCES) > marker.stat().st_mtime


def build_if_changed(root: Path, marker: Path, bun: Bun | None) -> bool:
    """Build the page if it changed; whether it was built. Without bun, a page built before is still served."""
    if not needs_build(root, marker):
        return False
    if bun is None and marker.is_file():
        log.warning('The page changed but bun is not installed (%s): serving it as it was last built', BUN_SITE)
        return False
    if bun is None:
        raise PageBuildError(f'running from source needs bun to build the page: install it from {BUN_SITE}')
    log.info('Building the page (bun run build:web): src/web changed')
    if not (root / 'node_modules').is_dir():
        bun(root, 'install', '--frozen-lockfile')
    bun(root, 'run', 'build:web')
    return True


def find_bun() -> str | None:
    """bun on the PATH, or where its installer puts it (~/.bun/bin, added to the PATH only by a new shell)."""
    installed = Path.home() / '.bun' / 'bin' / 'bun'
    return shutil.which('bun') or (str(installed) if installed.is_file() else None)


def from_source() -> None:
    """Before a run from source: the page built again if it changed. Stops the app, saying why, if it can't be."""
    if FROZEN:
        return
    exe = find_bun()
    try:
        build_if_changed(ROOT, WEB / 'index.html', Bun(exe) if exe else None)
    except PageBuildError as e:
        raise SystemExit(f'The page could not be built: {e}') from e
