"""▶ Play starting the port: the file as it is (a script through cmd.exe on Windows), its control port on, the game
folder for a binary elsewhere, never twice at once. A made-up port and its processes (fake_launch.py)."""

import os
import subprocess
from pathlib import Path

import pytest
from fake_launch import START_HERE, Processes, Shown, binary

from hyrule_progress.core import launcher
from hyrule_progress.core.launcher import Launcher


@pytest.fixture(autouse=True)
def linux(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(launcher, 'WINDOWS', False)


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


@pytest.mark.parametrize(('set_by_player', 'data'), [(None, None), ('/mine', '/mine')])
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

    assert processes.started[0][1]['env']['WIND_DATA'] == (data or str(tmp_path / 'game'))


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


def test_a_port_with_no_data_folder_variable_gets_only_its_control_port(tmp_path: Path):
    shown = Shown(tmp_path / 'game', START_HERE)
    shown.settings['game_exe'] = str(binary(tmp_path / 'build'))
    processes = Processes()

    Launcher(processes).start(shown)

    env = processes.started[0][1]['env']
    assert env['TIDE_CONTROL'] == '7778'
    assert None not in env
