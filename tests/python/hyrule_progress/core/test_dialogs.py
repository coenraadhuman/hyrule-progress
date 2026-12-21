"""The system's windows for picking a folder or a file: the desktop's own picker (zenity, kdialog) on Linux, Tk
elsewhere or when neither is there. Made-up pickers and a made-up Tk: no window opens."""

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from hyrule_progress.core import dialogs
from hyrule_progress.core.dialogs import Ask, DesktopPicker, pick_file, pick_folder

KINDS = (('Game', 'game.exe'), ('All files', '*.*'))


class Desktop:
    """zenity and kdialog as installed here: each answers (exit code, stdout, stderr), or raises."""

    def __init__(self, *installed: str, **answers: Any) -> None:
        self.installed = installed
        self.answers = answers
        self.ran: list[list[str]] = []

    def which(self, tool: str) -> str | None:
        return f'/usr/bin/{tool}' if tool in self.installed else None

    def run(self, cmd: list[str], **kw: Any) -> subprocess.CompletedProcess:
        self.ran.append(cmd)
        answer = self.answers[cmd[0]]
        if isinstance(answer, Exception):
            raise answer
        code, out, err = answer
        return subprocess.CompletedProcess(cmd, code, out, err)

    def picker(self) -> DesktopPicker:
        return DesktopPicker(self.run, self.which)


class Tk:
    """A made-up tkinter: its window and its pickers, answering `chosen`."""

    TclError = type('TclError', (Exception,), {})

    def __init__(self, chosen: str = '', broken: bool = False) -> None:
        self.chosen = chosen
        self.broken = broken
        self.asked: list[tuple[str, dict[str, Any]]] = []
        self.destroyed = False
        self.filedialog = SimpleNamespace(askdirectory=self.ask('folder'), askopenfilename=self.ask('file'))

    def ask(self, kind: str) -> Any:
        def ask(**kw: Any) -> str:
            self.asked.append((kind, kw))
            return self.chosen

        return ask

    def Tk(self) -> Any:
        if self.broken:
            raise self.TclError('no display')
        return SimpleNamespace(withdraw=lambda: None, attributes=lambda *a: None, destroy=self.destroy)

    def destroy(self) -> None:
        self.destroyed = True


@pytest.fixture
def tk(monkeypatch: pytest.MonkeyPatch) -> Tk:
    fake = Tk('/games/botw')
    monkeypatch.setitem(sys.modules, 'tkinter', fake)
    return fake


def on(monkeypatch: pytest.MonkeyPatch, desktop: Desktop | None = None, windows: bool = False) -> None:
    monkeypatch.setattr(dialogs, 'WINDOWS', windows)
    monkeypatch.setattr(dialogs, 'DESKTOP', (desktop or Desktop()).picker())


def test_the_desktops_own_folder_picker(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv('XDG_CURRENT_DESKTOP', 'GNOME')
    desktop = Desktop('zenity', 'kdialog', zenity=(0, '/games/botw\n', ''))
    on(monkeypatch, desktop)

    chosen = pick_folder('/games/', 'game.exe')

    assert chosen == '/games/botw'
    assert desktop.ran == [
        ['zenity', '--file-selection', '--directory', '--title=Select the game folder (the one with game.exe)',
         '--filename=/games/'],
    ]  # fmt: skip


def test_kde_gets_kdialog_first_and_a_file_its_file_picker(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv('XDG_CURRENT_DESKTOP', 'KDE')
    desktop = Desktop('zenity', 'kdialog', kdialog=(0, '/games/game.exe', ''))
    on(monkeypatch, desktop)

    chosen = pick_file('/games', 'Select game.exe', KINDS)

    assert chosen == '/games/game.exe'
    assert desktop.ran == [['kdialog', '--title', 'Select game.exe', '--getopenfilename', '/games']]


def test_a_picker_closed_without_a_pick_is_no_folder(monkeypatch: pytest.MonkeyPatch, tk: Tk):
    on(monkeypatch, Desktop('zenity', zenity=(1, '', '')))

    assert pick_folder('/games', 'game.exe') is None
    assert tk.asked == []


def test_a_picker_that_fails_gives_the_next_its_turn(monkeypatch: pytest.MonkeyPatch, tk: Tk):
    monkeypatch.delenv('XDG_CURRENT_DESKTOP', raising=False)
    desktop = Desktop('zenity', 'kdialog', zenity=(5, '', 'no display'), kdialog=OSError('gone'))
    on(monkeypatch, desktop)

    chosen = pick_folder(None, 'game.exe')

    assert [cmd[0] for cmd in desktop.ran] == ['zenity', 'kdialog']
    assert chosen == '/games/botw'
    assert tk.asked == [('folder', tk.asked[0][1])]
    assert tk.asked[0][1]['initialdir'] == str(Path.home())


def test_without_a_desktop_picker_tk_asks(monkeypatch: pytest.MonkeyPatch, tk: Tk):
    on(monkeypatch)

    chosen = pick_file('/games', 'Select game.exe', KINDS)

    assert chosen == '/games/botw'
    assert tk.asked == [('file', {'parent': tk.asked[0][1]['parent'], 'initialdir': '/games',
                                  'title': 'Select game.exe', 'filetypes': list(KINDS)})]  # fmt: skip
    assert tk.destroyed


def test_windows_always_asks_tk(monkeypatch: pytest.MonkeyPatch, tk: Tk):
    desktop = Desktop('zenity', zenity=(0, '/elsewhere', ''))
    on(monkeypatch, desktop, windows=True)

    chosen = pick_folder('C:/Games', 'game.exe')

    assert chosen == '/games/botw'
    assert desktop.ran == []
    assert tk.asked[0][1]['mustexist'] is True


def test_tk_cancelled_is_no_folder(monkeypatch: pytest.MonkeyPatch, tk: Tk):
    on(monkeypatch)
    tk.chosen = ''

    assert pick_folder('/games', 'game.exe') is None


@pytest.mark.parametrize(
    ('ask', 'says'),
    [
        (Ask('/games', 'Select a folder'), 'Could not open a folder window here. Install zenity or kdialog, or type'),
        (Ask('/games', 'Select a file', KINDS), 'Could not open a file window here (no display). Install zenity'),
    ],
)
def test_no_window_at_all_says_what_to_do(monkeypatch: pytest.MonkeyPatch, ask: Ask, says: str):
    on(monkeypatch)
    monkeypatch.setitem(sys.modules, 'tkinter', Tk(broken=True))

    with pytest.raises(ValueError, match=r'^' + says.replace('(', r'\(').replace(')', r'\)')):
        dialogs.pick(ask)


def test_without_tk_on_linux_the_folder_is_typed_in(monkeypatch: pytest.MonkeyPatch):
    on(monkeypatch)
    monkeypatch.setitem(sys.modules, 'tkinter', None)

    with pytest.raises(ValueError, match='type the folder in'):
        pick_folder('/games', 'game.exe')


def test_on_windows_a_broken_tk_is_a_bug_shown_as_it_is(monkeypatch: pytest.MonkeyPatch):
    fake = Tk(broken=True)
    monkeypatch.setitem(sys.modules, 'tkinter', fake)
    on(monkeypatch, windows=True)

    with pytest.raises(fake.TclError):
        pick_folder('C:/Games', 'game.exe')


def test_the_real_desktop_tools():
    picker = DesktopPicker()

    assert (picker.run, picker.which) == (subprocess.run, dialogs.shutil.which)
