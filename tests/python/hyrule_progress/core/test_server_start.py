"""Starting the app: on the first free port from --port on, or bringing the copy already running to the front; then
the map caught up, the phone view and the update check started, and the page shown in the app window or the
browser until it is closed. A made-up world (fake_start.py): nothing listens and no window opens."""

import logging
from pathlib import Path
from typing import Any

import pytest
from fake_start import Running, Server, Service, Watch, Window, shown

from hyrule_progress.core import server
from hyrule_progress.core.game import Game


@pytest.fixture(autouse=True)
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    Server.taken, Server.made = set(), []
    for name, fake in [('EmbeddedServer', Server), ('FolderWatch', Watch), ('RUNNING', Running()), ('DATA', tmp_path),
                       ('WINDOW', Window()), ('LAN', Service()), ('UPDATES', Service())]:  # fmt: skip
        monkeypatch.setattr(server, name, fake)


def test_the_options_and_their_defaults(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv('PORT', raising=False)
    plain = server.options([])
    monkeypatch.setenv('PORT', '9000')

    assert (plain.port, plain.host, plain.browser, plain.no_browser, plain.save_dir) == (8788, '127.0.0.1', 0, 0, None)
    assert server.options(['--no-browser', '--save-dir', '/s']).port == 9000
    assert server.browse_host('0.0.0.0') == 'localhost'
    assert server.browse_host('192.168.1.5') == '192.168.1.5'


def test_the_first_free_port_from_the_one_asked(games: dict[str, Game]):
    Server.taken = {8788}

    state, srv = server.listen(games, server.options(['--port', '8788']))

    assert [s.port for s in Server.made] == [8788, 8789]
    assert srv.done == ['start']
    assert state.follow_saves.__self__.followed == [state.view.save_dir]


@pytest.mark.parametrize(('flags', 'focused'), [([], [(8789, 'http://localhost:8789/')]), (['--no-browser'], [])])
def test_a_second_launch_brings_the_first_to_the_front(
    monkeypatch: pytest.MonkeyPatch, games: dict[str, Game], flags: list[str], focused: list
):
    monkeypatch.setattr(server, 'RUNNING', running := Running(8789))
    Server.taken = {8788}

    assert server.listen(games, server.options(['--port', '8788', *flags])) is None
    assert running.focused == focused


def test_no_free_port(games: dict[str, Game], caplog: pytest.LogCaptureFixture):
    Server.taken = set(range(8788, 8788 + server.PORTS_TRIED))

    assert server.listen(games, server.options(['--port', '8788'])) is None
    assert caplog.records[-1].message == 'No free port found.'


@pytest.mark.parametrize(
    ('state', 'upgrades', 'icons'),
    [
        (shown(ready=False, build=True), 0, False),
        (shown(build=True, icons=True), 1, False),
        (shown(icons=True), 0, True),
        (shown(), 0, False),
    ],
)
def test_the_map_is_caught_up_in_the_background(monkeypatch: pytest.MonkeyPatch, state: Any, upgrades: int, icons):
    threads: list[Any] = []
    monkeypatch.setattr(server.threading, 'Thread', lambda target, daemon: threads.append(target) or Window())

    server.catch_up(state)

    assert (state.upgrades, bool(threads)) == (upgrades, icons)


@pytest.mark.parametrize(('flags', 'lan'), [([], [True]), (['--host', '0.0.0.0'], [])])
def test_the_phone_view_and_update_check_start_with_the_app(flags: list[str], lan: list):
    state = shown(lan=True)
    srv = Server(None, '127.0.0.1', 8790, None)

    server.start_services(state, srv, server.options(flags))

    assert (server.WINDOW.url, server.WINDOW.server, server.LAN.port) == ('http://localhost:8790/', srv, 8790)
    phone_view: Any = server.LAN
    updates: Any = server.UPDATES
    assert [s is state for s in phone_view.started] == lan
    assert updates.started == [state]


@pytest.mark.parametrize(
    ('flags', 'opens', 'done', 'browser'),
    [(['--no-browser'], True, ['wait'], []), ([], True, ['stop'], []), ([], False, ['wait'], [0.6]),
     (['--browser'], True, ['wait'], [0.6])],
)  # fmt: skip
def test_the_page_in_the_app_window_or_the_browser(
    monkeypatch: pytest.MonkeyPatch, flags: list[str], opens: bool, done: list, browser: list
):
    monkeypatch.setattr(server, 'WINDOW', window := Window(opens))
    srv = Server(None, '127.0.0.1', 8788, None)

    server.show(srv, server.options(flags))

    assert (srv.done, window.later) == (done, browser)


def test_the_whole_start(monkeypatch: pytest.MonkeyPatch, games: dict[str, Game], caplog: pytest.LogCaptureFixture):
    caplog.set_level(logging.INFO)
    asked: list[Any] = []
    monkeypatch.setattr(server, 'FROZEN', True)
    monkeypatch.setattr(server, 'WINDOWS', False)
    monkeypatch.setattr(server, 'restore_system_libraries', asked.append)
    monkeypatch.setattr(server, 'start_log', lambda frozen, log_file: asked.append((frozen, log_file)))
    monkeypatch.setattr(server, 'OLD_APPS', Path('/old'))
    monkeypatch.setattr(server.oldapps, 'adopt', lambda data, old: ['Copied your old markers'])
    monkeypatch.setattr(server, 'move_old_data', lambda data: None)

    server.main(games, ['--no-browser', '--port', '8788'])

    assert asked == [server.os.environ, (True, server.LOG)]
    said = [r.message for r in caplog.records]
    assert said[0].startswith('--- HyruleProgress ')
    assert 'Copied your old markers' in said
    assert said[-2:] == ['Serving http://localhost:8788/', 'Stopped.']


def test_a_second_launch_stops_at_once(monkeypatch: pytest.MonkeyPatch, games: dict[str, Game]):
    monkeypatch.setattr(server, 'start_log', lambda frozen, log_file: None)
    monkeypatch.setattr(server, 'RUNNING', Running(8788))

    server.main(games, ['--no-browser', '--port', '8788'])

    assert Server.made == []


def test_run_lets_the_tile_workers_be_workers(monkeypatch: pytest.MonkeyPatch, games: dict[str, Game]):
    ran: list[Any] = []
    monkeypatch.setattr('multiprocessing.freeze_support', lambda: ran.append('workers'))
    monkeypatch.setattr(server, 'main', ran.append)

    server.run(games)

    assert ran == ['workers', games]


def test_the_phone_views_listener_is_the_read_only_page(games: dict[str, Game]):
    state, _ = server.listen(games, server.options([]))

    srv = server.lan_listener(state, '192.168.1.5', 8788)

    assert (srv.host, srv.port, srv.done) == ('192.168.1.5', 8788, ['start'])
