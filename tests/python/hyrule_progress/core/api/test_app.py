"""The app around the map: who is asking, view settings, markers, the window, the update check and the phone view."""

from pathlib import Path

from api_client import make

from hyrule_progress.core.game import Game
from hyrule_progress.core.paths import VERSION

MARKER = {'id': 'm1', 'x': 1, 'z': 2, 'title': 'Made up'}


def test_ping_says_which_app_answers_and_for_whom(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    here = app.local.get('/api/ping').json()
    phone = app.remote.get('/api/ping').json()

    assert here == {'app': 'hyrule-progress', 'version': VERSION, 'mode': 'browser', 'remote': False, 'markers': True}
    assert (phone['remote'], phone['markers']) == (True, False)


def test_view_settings_are_kept_for_this_pc_only(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    saved = app.post('/api/prefs', {'layer': 'shrines'}).json()

    assert saved['ok'] is True
    assert app.local.get('/api/prefs').json()['layer'] == 'shrines'
    assert app.remote.get('/api/prefs').json() == {}


def test_markers_are_saved_and_read_back(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    saved = app.post('/api/markers', {'markers': [MARKER]}).json()

    assert saved['ok'] is True
    assert [m['id'] for m in app.remote.get('/api/markers').json()['markers']] == ['m1']


def test_a_bad_marker_is_refused(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.post('/api/markers', {'markers': [{'x': 1}]})

    assert (r.status_code, r.json()) == (400, {'error': 'a marker needs an id'})


def test_the_mini_map(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    changed = app.post('/api/window', {'mode': 'mini'}).json()
    now = app.local.get('/api/window').json()
    wrong = app.post('/api/window', {'mode': 'huge'})

    assert changed == {'ok': True, 'view': 'mini'}
    assert now == {'view': 'mini', 'window': False}
    assert wrong.status_code == 400


def test_a_second_launch_brings_the_window_forward(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.post('/api/focus').json()

    assert r == {'ok': True, 'mode': 'browser'}
    assert app.window.focused == 1


def test_quit_answers_and_then_quits(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.post('/api/quit').json()

    assert r == {'ok': True}
    assert app.calls.quits == 1


def test_open_in_the_browser(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    assert app.post('/api/open-browser').json() == {'ok': True}
    assert app.calls.browsers == 1


def test_the_update_check_can_be_turned_off(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    off = app.post('/api/update', {'enabled': False}).json()

    assert off['enabled'] is False
    assert app.local.get('/api/update').json()['enabled'] is False


def test_the_phone_view_can_be_turned_on(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    on = app.post('/api/lan', {'enabled': True}).json()
    now = app.local.get('/api/lan').json()

    assert (on['enabled'], on['markers']) == (True, False)
    assert now['url'] == 'http://lan/'


def test_phones_may_edit_markers_once_allowed(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.post('/api/lan/markers', {'enabled': True}).json()

    assert r['markers'] is True
    assert app.state.cfg['lan_markers'] is True
    assert app.remote.get('/api/ping').json()['markers'] is True
