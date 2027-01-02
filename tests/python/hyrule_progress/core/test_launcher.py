"""▶ Play: the game's PC port started with Link's position on, from the file the player picked or the game folder.
A made-up port, its processes and the file window (fake_launch.py): nothing starts and no window opens."""

import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from fake_launch import PORT, START, START_HERE, Picker, Processes, Shown, binary

from hyrule_progress.core import dialogs, launcher
from hyrule_progress.core.game import PortStart
from hyrule_progress.core.launcher import Launcher


@pytest.fixture(autouse=True)
def linux(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(launcher, 'WINDOWS', False)


def test_the_game_in_the_game_folder(tmp_path: Path):
    exe = binary(tmp_path / 'game')

    status = Launcher(Processes()).status(Shown(tmp_path / 'game'))

    assert status == {'exe': str(exe), 'chosen': False, 'started': False, 'port': PORT}


@pytest.mark.parametrize(('start', 'live', 'port'), [(None, True, PORT), (START, False, None)])
def test_a_game_that_cant_be_followed_isnt_started(tmp_path: Path, start: PortStart | None, live: bool, port: Any):
    binary(tmp_path)
    shown = Shown(tmp_path, start, live)
    play = Launcher(Processes(), Picker(binary(tmp_path / 'b')))

    assert play.status(shown) == {'exe': None, 'chosen': False, 'started': False, 'port': port}
    with pytest.raises(ValueError, match="Wind can't be started from the map"):
        play.choose(shown)
    with pytest.raises(ValueError, match=re.escape('wind not found: choose it in Settings -> Live position.')):
        play.start(shown)


def test_the_appimage_picked_is_kept(tmp_path: Path):
    shown = Shown(tmp_path / 'game')
    appimage = binary(tmp_path / 'apps', 'Wind_Port-1.0.AppImage')
    pick = Picker(appimage)

    status = Launcher(Processes(), pick).choose(shown)

    assert pick.asked == [
        (str(tmp_path / 'game'), 'Select wind or its AppImage', (('Wind Port', 'wind *.AppImage'), ('All files', '*')))
    ]
    assert (shown.settings, shown.saved) == ({'game_exe': str(appimage)}, 1)
    assert (status['exe'], status['chosen']) == (str(appimage), True)


@pytest.mark.parametrize(
    ('name', 'executable'), [('Other-1.0.AppImage', True), ('Wind-1.0.AppImage', False), ('wind.cmd', True)]
)
def test_only_the_ports_own_file_is_taken(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, name: str, executable: bool):
    monkeypatch.setattr(launcher.os, 'access', lambda path, mode: executable)  # (Windows has no executable bit)
    shown = Shown(None)
    pick = Picker(binary(tmp_path, name, executable))

    with pytest.raises(ValueError, match=r'^Pick wind or its AppImage \(made executable with chmod \+x\)\.$'):
        Launcher(Processes(), pick).choose(shown)
    assert shown.settings == {}
    assert pick.asked[0][0] is None


def test_a_port_with_no_appimage_takes_only_its_binary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setattr(launcher.os, 'access', lambda path, mode: True)
    shown = Shown(None, START_HERE)
    pick = Picker(binary(tmp_path, 'Tide_Port-1.0.AppImage'))

    with pytest.raises(ValueError, match=r'^Pick wind\.$'):
        Launcher(Processes(), pick).choose(shown)
    assert pick.asked[0][1:] == ('Select wind', (('Tide Port', 'wind'), ('All files', '*')))


def test_a_file_window_closed_without_a_pick_keeps_what_was_there(tmp_path: Path):
    exe = binary(tmp_path)
    shown = Shown(tmp_path)

    status = Launcher(Processes(), Picker(None)).choose(shown)

    assert (shown.saved, status['exe']) == (0, str(exe))


def test_a_kept_file_that_is_gone_falls_back_to_the_game_folder(tmp_path: Path):
    exe = binary(tmp_path / 'game')
    shown = Shown(tmp_path / 'game')
    shown.settings['game_exe'] = str(tmp_path / 'gone' / 'wind')

    assert Launcher(Processes()).exe(shown) == exe


def test_on_windows_a_script_that_starts_the_game(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(launcher, 'WINDOWS', True)
    script = binary(tmp_path, 'wind.CMD')
    pick = Picker(script)
    processes = Processes()
    play = Launcher(processes, pick)

    play.choose(shown := Shown(None))
    play.start(shown)

    assert pick.asked[0][1:] == (
        'Select wind or the .cmd you start it with',
        (('Wind Port', 'wind *.cmd *.bat'), ('All files', '*.*')),
    )
    cmd, kw = processes.started[0]
    assert cmd == ['cmd.exe', '/c', str(script)]
    assert kw['creationflags'] == launcher.NEW_GROUP | launcher.DETACHED
    assert processes.ran == [['tasklist', '/FI', 'IMAGENAME eq wind.exe', '/NH', '/FO', 'CSV']]


def test_on_windows_another_file_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(launcher, 'WINDOWS', True)
    pick = Picker(binary(tmp_path, 'other.exe'))

    with pytest.raises(ValueError, match=r'^Pick wind or a \.cmd/\.bat that starts it\.$'):
        Launcher(Processes(), pick).choose(Shown(None))


def test_the_real_processes_window_and_bundle(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(sys, '_MEIPASS', '/tmp/_MEI2', raising=False)

    play = Launcher()

    assert (play.processes, play.pick, play.bundle) == (subprocess, dialogs.pick_file, '/tmp/_MEI2')
