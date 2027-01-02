"""A made-up PC port for core/launcher.py (Wind Port): what the launcher reads of the app, the port's processes, the
file window and the files picked in it. Nothing starts and no window opens."""

import subprocess
import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from hyrule_progress.core.game import PortStart

START = PortStart('Wind Port', 'wind', 'WIND_CONTROL', 'WIND_DATA')
START_HERE = PortStart('Tide Port', None, 'TIDE_CONTROL', None)  # no AppImage, always started in its own folder
PORT = 7778


class Shown:
    """What the launcher reads of the app: the game shown, its settings and install, its live position."""

    def __init__(self, install: Path | None, start: PortStart | None = START, live: bool = True) -> None:
        self.game = SimpleNamespace(name='Wind', exe_names=('wind.exe', 'wind'), exe='wind', port_start=start)
        self.view = SimpleNamespace(live=SimpleNamespace(port=PORT) if live else None)
        self.settings: dict[str, Any] = {}
        self.install = {'path': str(install)} if install else None
        self.lock = threading.Lock()
        self.saved = 0

    def save(self) -> None:
        self.saved += 1


class Processes:
    """subprocess as the launcher uses it: run (is the port running already?) and Popen (start it)."""

    def __init__(self, running: bool | Exception = False, fails: bool = False) -> None:
        self.running = running
        self.fails = fails
        self.alive = True
        self.ran: list[list[str]] = []
        self.started: list[tuple[list[str], dict[str, Any]]] = []

    def run(self, cmd: list[str], **kw: Any) -> subprocess.CompletedProcess:
        self.ran.append(cmd)
        if isinstance(self.running, Exception):
            raise self.running
        return subprocess.CompletedProcess(cmd, 0 if self.running else 1, '"WIND.EXE","1"' if self.running else '')

    def Popen(self, cmd: list[str], **kw: Any) -> Any:
        self.started.append((cmd, kw))
        if self.fails:
            raise OSError('no exec')
        return SimpleNamespace(poll=lambda: None if self.alive else 0)


class Picker:
    def __init__(self, chosen: Path | None) -> None:
        self.chosen = chosen
        self.asked: list[tuple[Any, ...]] = []

    def __call__(self, *asked: Any) -> str | None:
        self.asked.append(asked)
        return str(self.chosen) if self.chosen else None


def binary(folder: Path, name: str = 'wind', executable: bool = True) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text('')
    (folder / name).chmod(0o755 if executable else 0o644)
    return folder / name
