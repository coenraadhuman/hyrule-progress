"""▶ Play: start the game's PC port with Link's position on, for a game that says how (Game.port_start: Savage Wind
for Breath of the Wild). Its control port goes in the environment of the process started here only: nothing in the
game or its folder changes. The file started is the one the player picked in the file window, or the game binary in
the game folder; the page can only ask to start it, never say what."""

import logging
import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

from .dialogs import pick_file
from .game import PortStart
from .paths import WINDOWS
from .unbundle import NoBundleDllDirectory, unbundled_env

log = logging.getLogger(__name__)

SCRIPTS = ('.cmd', '.bat')  # Windows: a script that starts the game (a dev build that needs its own PATH, say)
APPIMAGE = '.appimage'  # Linux: a port's releases are an AppImage
CHECK_TIMEOUT_S = 5  # asking the system what runs
NEW_GROUP = getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)  # (Windows only)
DETACHED = getattr(subprocess, 'DETACHED_PROCESS', 0)  # no console window for a .cmd (Windows only)
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def game_file_ok(path: str, names: tuple[str, str], appimage_word: str | None) -> bool:
    """The port's own binary (names), a .cmd/.bat that starts it (Windows) or its AppImage (Linux, for a port whose
    AppImage is the game): an AppImage must be executable (chmod +x), as for starting it by hand."""
    p = Path(path)
    if not p.is_file():
        return False
    suffix = p.suffix.lower()
    if suffix == APPIMAGE:
        return not WINDOWS and bool(appimage_word) and appimage_word in p.name.lower() and os.access(p, os.X_OK)
    return p.name.lower() in names or (WINDOWS and suffix in SCRIPTS)


def file_kinds(start: PortStart, exe: str) -> tuple[tuple[str, str], ...]:
    if WINDOWS:
        return (start.name, f'{exe} *.cmd *.bat'), ('All files', '*.*')
    return (start.name, f'{exe} *.AppImage' if start.appimage_word else exe), ('All files', '*')


def also_takes(start: PortStart) -> str:
    """What else the file window takes besides the binary."""
    if WINDOWS:
        return ' or the .cmd you start it with'
    return ' or its AppImage' if start.appimage_word else ''


def command(exe: Path) -> list[str]:
    """A script through cmd.exe, anything else as it is."""
    return ['cmd.exe', '/c', str(exe)] if WINDOWS and exe.suffix.lower() in SCRIPTS else [str(exe)]


def detached() -> dict[str, Any]:
    """In its own process group: closing the map leaves the game running."""
    return {'creationflags': NEW_GROUP | DETACHED} if WINDOWS else {'start_new_session': True}


def running_check(names: tuple[str, str]) -> tuple[list[str], dict[str, Any]]:
    """The command (and its options) that says whether the port runs, with or without its control port."""
    if WINDOWS:
        return ['tasklist', '/FI', f'IMAGENAME eq {names[0]}', '/NH', '/FO', 'CSV'], {'creationflags': NO_WINDOW}
    return ['pgrep', '-x', names[1]], {}


def _play(state) -> tuple[PortStart, int] | None:
    """How to start the game shown and its control port, when it can be started from the map."""
    start, live = state.game.port_start, state.view.live
    return (start, live.port) if start and live else None


def _in_game_folder(state) -> Path | None:
    install = (state.install or {}).get('path')
    found = [Path(install) / name for name in state.game.exe_names] if install else []
    return next((p for p in found if p.is_file()), None)


class Launcher:
    """Starts the port (processes: subprocess or a made-up one) from the file picked (pick: the file window), keeping
    it out of the packaged app's unpacked folder (bundle: PyInstaller's, when packaged)."""

    def __init__(self, processes=subprocess, pick=pick_file, bundle=None):
        self.processes = processes
        self.pick = pick
        self.bundle = bundle or getattr(sys, '_MEIPASS', None)
        self.lock = threading.Lock()
        self.proc = None

    def exe(self, state) -> Path | None:
        play = _play(state)
        if play is None:
            return None
        chosen = state.settings.get('game_exe')
        if chosen and game_file_ok(chosen, state.game.exe_names, play[0].appimage_word):
            return Path(chosen)
        return _in_game_folder(state)

    def status(self, state) -> dict[str, Any]:
        exe, live = self.exe(state), state.view.live
        with self.lock:
            started = self._alive()
        return {
            'exe': str(exe) if exe else None,
            'chosen': bool(state.settings.get('game_exe')),
            'started': started,
            'port': live.port if live else None,
        }

    def choose(self, state) -> dict[str, Any]:
        """The file window, for the port's own file; kept in the game's settings."""
        play, exe, game = _play(state), self.exe(state), state.game
        if play is None:
            raise ValueError(f"{game.name} can't be started from the map.")
        title = f'Select {game.exe}{also_takes(play[0])}'
        chosen = self.pick(
            str(exe.parent) if exe else (state.install or {}).get('path'), title, file_kinds(play[0], game.exe)
        )
        if chosen:
            _keep(state, chosen, play[0])
        return self.status(state)

    def start(self, state) -> dict[str, Any]:
        play, exe = _play(state), self.exe(state)
        if play is None or exe is None:
            raise ValueError(f'{state.game.exe} not found: choose it in Settings -> Live position.')
        with self.lock:
            if self._alive() or self._running(state.game.exe_names):
                raise ValueError(
                    f'{play[0].name} is already running. To follow Link live, close it and start it here again.'
                )
            self.proc = self._spawn(exe, self._env(state, exe, play))
        return self.status(state)

    def _alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def _running(self, names: tuple[str, str]) -> bool:
        cmd, kw = running_check(names)
        try:
            r = self.processes.run(cmd, capture_output=True, text=True, timeout=CHECK_TIMEOUT_S, **kw)
        except OSError, subprocess.TimeoutExpired:
            return False
        return names[0] in r.stdout.lower() if WINDOWS else r.returncode == 0

    def _env(self, state, exe: Path, play: tuple[PortStart, int]) -> dict[str, str]:
        """The app's environment for the port, with its control port on; a binary outside the game folder this map
        reads is pointed at that folder, as a launcher script would."""
        start, port = play
        env = unbundled_env(os.environ, self.bundle)
        env[start.port_var] = str(port)
        install = (state.install or {}).get('path')
        elsewhere = install and exe.name.lower() in state.game.exe_names and Path(install) != exe.parent
        if elsewhere and start.data_var and start.data_var not in env:
            env[start.data_var] = install
        return env

    def _spawn(self, exe: Path, env: dict[str, str]):
        log.info('Starting %s', exe)
        try:
            with NoBundleDllDirectory(self.bundle):
                return self.processes.Popen(
                    command(exe),
                    cwd=str(exe.parent),
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    **detached(),
                )
        except OSError as e:
            raise ValueError(f'Could not start {exe.name}: {e}') from e


def _keep(state, chosen: str, start: PortStart) -> None:
    if not game_file_ok(chosen, state.game.exe_names, start.appimage_word):
        raise ValueError(f'Pick {state.game.exe}{_pick_also(start)}.')
    with state.lock:
        state.settings['game_exe'] = str(Path(chosen))
        state.save()


def _pick_also(start: PortStart) -> str:
    if WINDOWS:
        return ' or a .cmd/.bat that starts it'
    return ' or its AppImage (made executable with chmod +x)' if start.appimage_word else ''
