"""▶ Play: the game's PC port started with Link's position on, from the file the player picked or the game folder.
A made-up port, its processes and the file window (fake_launch.py): nothing starts and no window opens."""

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from fake_launch import PORT, START, Picker, Processes, Shown, binary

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
def test_only_the_ports_own_file_is_taken(tmp_path: Path, name: str, executable: bool):
    shown = Shown(None)
    pick = Picker(binary(tmp_path, name, executable))

    with pytest.raises(ValueError, match=r'^Pick wind or its AppImage \(made executable with chmod \+x\)\.$'):
        Launcher(Processes(), pick).choose(shown)
    assert shown.settings == {}
    assert pick.asked[0][0] is None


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


def test_the_appimage_starts_itself_with_the_control_port_on(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv('APPIMAGE', '/apps/hyrule-progress.AppImage')
    shown = Shown(tmp_path / 'game')
    appimage = binary(tmp_path / 'apps', 'Wind_Port-1.0.AppImage')
    shown.settings['game_exe'] = str(appimage)
    processes = Processes()

    status = Launcher(processes).start(shown)

    cmd, kw = processes.started[0]
    assert cmd == [str(appimage)]
    assert (kw['cwd'], kw['start_new_session'], kw['env']['WIND_CONTROL']) == (str(appimage.parent), True, '7778')
    assert 'APPIMAGE' not in kw['env']
    assert 'WIND_DATA' not in kw['env']
    assert processes.ran == [['pgrep', '-x', 'wind']]
    assert status['started'] is True


@pytest.mark.parametrize(('set_by_player', 'data'), [(None, 'game'), ('/mine', '/mine')])
def test_the_ports_binary_elsewhere_reads_the_game_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, set_by_player: str | None, data: str
):
    monkeypatch.delenv('WIND_DATA', raising=False)
    if set_by_player:
        monkeypatch.setenv('WIND_DATA', set_by_player)
    shown = Shown(tmp_path / 'game')
    shown.settings['game_exe'] = str(binary(tmp_path / 'build'))
    processes = Processes()

    Launcher(processes).start(shown)

    assert processes.started[0][1]['env']['WIND_DATA'] == str(tmp_path / data)


def test_a_port_already_running_isnt_started_again(tmp_path: Path):
    binary(tmp_path)
    processes = Processes(running=True)
    play = Launcher(processes)

    with pytest.raises(ValueError, match=r'^Wind Port is already running\. To follow Link live, close it and start'):
        play.start(Shown(tmp_path))
    assert processes.started == []


def test_the_one_started_here_is_still_running(tmp_path: Path):
    binary(tmp_path)
    processes = Processes()
    play = Launcher(processes)
    play.start(Shown(tmp_path))

    with pytest.raises(ValueError, match='already running'):
        play.start(Shown(tmp_path))
    processes.alive = False
    play.start(Shown(tmp_path))

    assert len(processes.started) == 2
    assert len(processes.ran) == 2


@pytest.mark.parametrize('error', [OSError('no pgrep'), subprocess.TimeoutExpired('pgrep', 5)])
def test_no_answer_on_what_runs_is_taken_as_nothing(tmp_path: Path, error: Exception):
    binary(tmp_path)
    processes = Processes(running=error)

    Launcher(processes).start(Shown(tmp_path))

    assert len(processes.started) == 1


def test_a_port_that_wont_start_says_why(tmp_path: Path):
    binary(tmp_path)

    with pytest.raises(ValueError, match=r'^Could not start wind: no exec$'):
        Launcher(Processes(fails=True)).start(Shown(tmp_path))


def test_the_packaged_apps_folder_stays_out_of_the_games_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv('PATH', os.pathsep.join(['/tmp/_MEI1', '/usr/bin']))
    binary(tmp_path)
    processes = Processes()

    Launcher(processes, bundle='/tmp/_MEI1').start(Shown(tmp_path))

    assert processes.started[0][1]['env']['PATH'] == '/usr/bin'


def test_the_real_processes_window_and_bundle(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(sys, '_MEIPASS', '/tmp/_MEI2', raising=False)

    play = Launcher()

    assert (play.processes, play.pick, play.bundle) == (subprocess, dialogs.pick_file, '/tmp/_MEI2')
