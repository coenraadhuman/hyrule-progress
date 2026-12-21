"""The system's windows for picking a folder or a file: on Linux the desktop's own picker through zenity (GNOME and
most others) or kdialog (KDE, Steam Deck), and Tk on Windows and macOS or when neither is there. One at a time."""

import logging
import os
import shutil
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path

from .paths import WINDOWS

log = logging.getLogger(__name__)

PICK_TIMEOUT_S = 900  # a picker still open after this long is given up on
CANCELLED = 1  # zenity's and kdialog's exit code for a window closed without a pick (and nothing on stderr)
MAX_ERROR = 200
NO_FOLDER_WINDOW = 'Could not open a folder window here. Install zenity or kdialog, or type the folder in.'
NO_FILE_WINDOW = 'Could not open a file window here ({}). Install zenity or kdialog.'

_lock = threading.Lock()


@dataclass(frozen=True)
class Ask:
    """What to pick: a folder, or with kinds ((name, patterns) as Tk takes them) a file."""

    start: str
    title: str
    kinds: tuple[tuple[str, str], ...] = ()

    @property
    def folder(self) -> bool:
        return not self.kinds


def desktop_pickers(ask: Ask) -> list[list[str]]:
    """The zenity and kdialog commands for it, the desktop's own first."""
    if ask.folder:
        tools = [
            [
                'zenity',
                '--file-selection',
                '--directory',
                f'--title={ask.title}',
                f'--filename={ask.start.rstrip("/")}/',
            ],
            ['kdialog', '--title', ask.title, '--getexistingdirectory', ask.start],
        ]
    else:
        tools = [
            ['zenity', '--file-selection', f'--title={ask.title}', f'--filename={ask.start.rstrip("/")}/'],
            ['kdialog', '--title', ask.title, '--getopenfilename', ask.start],
        ]
    if 'KDE' in os.environ.get('XDG_CURRENT_DESKTOP', '').upper():
        tools.reverse()
    return tools


class DesktopPicker:
    """Runs the desktop's pickers (run and which: subprocess.run and shutil.which, or made-up ones)."""

    def __init__(self, run=subprocess.run, which=shutil.which):
        self.run = run
        self.which = which

    def pick(self, ask: Ask) -> tuple[bool, str | None]:
        """(shown, path): shown is False when no picker could open a window."""
        for cmd in desktop_pickers(ask):
            answer = self._answer(cmd) if self.which(cmd[0]) else None
            if answer:
                return answer
        return False, None

    def _answer(self, cmd: list[str]) -> tuple[bool, str | None] | None:
        """(True, path or None when cancelled), or None when this picker failed."""
        try:
            r = self.run(cmd, capture_output=True, text=True, timeout=PICK_TIMEOUT_S)
        except OSError, subprocess.TimeoutExpired:
            return None
        if r.returncode == 0:
            return True, r.stdout.strip() or None
        if r.returncode == CANCELLED and not r.stderr.strip():
            return True, None
        log.warning('%s failed (%s): %s', cmd[0], r.returncode, r.stderr.strip()[:MAX_ERROR])
        return None


DESKTOP = DesktopPicker()


def pick(ask: Ask) -> str | None:
    """The path picked, or None when the window was closed without one."""
    with _lock:
        if not WINDOWS:
            shown, chosen = DESKTOP.pick(ask)
            if shown:
                return chosen
        return tk_pick(ask)


def tk_pick(ask: Ask) -> str | None:
    """Tk's picker, on top of everything."""
    root = _tk_root(ask)
    root.withdraw()
    root.attributes('-topmost', True)
    from tkinter import filedialog

    try:
        if ask.folder:
            chosen = filedialog.askdirectory(parent=root, mustexist=True, initialdir=ask.start, title=ask.title)
        else:
            chosen = filedialog.askopenfilename(
                parent=root, initialdir=ask.start, title=ask.title, filetypes=list(ask.kinds)
            )
    finally:
        root.destroy()
    return chosen or None


def _tk_root(ask: Ask):
    try:
        import tkinter
    except ImportError as e:  # a Python without Tk
        return _no_window(ask, e)
    try:
        return tkinter.Tk()
    except tkinter.TclError as e:  # no display
        return _no_window(ask, e)


def _no_window(ask: Ask, error: Exception):
    """Windows always has Tk: there it is a bug, shown as it is; elsewhere the player is told what to do."""
    if WINDOWS:
        raise error
    log.warning('No picker window: %s', error)
    raise ValueError(NO_FOLDER_WINDOW if ask.folder else NO_FILE_WINDOW.format(error)) from error


def pick_folder(initial: str | None = None, exe: str = 'the game') -> str | None:
    """The game folder, picked in the system's folder window."""
    return pick(Ask(initial or str(Path.home()), f'Select the game folder (the one with {exe})'))


def pick_file(start: str | None, title: str, kinds: tuple[tuple[str, str], ...]) -> str | None:
    """A file of one of the kinds, picked in the system's file window."""
    return pick(Ask(start or str(Path.home()), title, kinds))
