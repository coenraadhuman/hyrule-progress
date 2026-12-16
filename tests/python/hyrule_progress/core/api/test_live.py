"""Link's position while the game runs, starting the game and teleporting: only for a game whose PC port reports
the position."""

from pathlib import Path

from api_client import FakeLive, LiveBotW, make

from hyrule_progress.core.game import Game


def live_app(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, {**games, 'botw': LiveBotW()})
    app.state.live = FakeLive()
    return app


def test_a_game_without_a_live_position(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    assert app.remote.get('/api/live').json() == {'live': False, 'reason': 'none'}


def test_links_position_while_the_game_runs(tmp_path: Path, games: dict[str, Game]):
    app = live_app(tmp_path, games)

    assert app.remote.get('/api/live').json() == {'live': True, 'x': 1.0, 'y': 2.0, 'z': 3.0}


def test_teleport_sends_the_spot_to_the_game(tmp_path: Path, games: dict[str, Game]):
    app = live_app(tmp_path, games)

    r = app.post('/api/teleport', {'x': 1, 'y': 2, 'z': 3}).json()

    assert r == {'ok': True}
    assert app.state.live.teleports == [(1, 2, 3)]


def test_no_teleport_in_a_game_without_a_live_position(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.post('/api/teleport', {'x': 1, 'y': 2, 'z': 3})

    assert (r.status_code, r.json()) == (404, {'error': 'not found'})


def test_choosing_and_starting_the_game(tmp_path: Path, games: dict[str, Game]):
    app = live_app(tmp_path, games)

    chosen = app.post('/api/game/choose').json()
    started = app.post('/api/game/start').json()

    assert chosen['chosen'] is True
    assert started['started'] is True
    assert app.local.get('/api/game').json()['started'] is True


def test_a_game_that_cant_start_says_why(tmp_path: Path, games: dict[str, Game]):
    app = live_app(tmp_path, games)
    app.launcher.refuse = 'Savage Wind is already running.'

    r = app.post('/api/game/start')

    assert (r.status_code, r.json()) == (400, {'error': 'Savage Wind is already running.'})
