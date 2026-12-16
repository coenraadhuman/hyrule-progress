"""What every request goes through: other websites can't post, other devices only read (and save markers when
allowed), and errors come back as {'error': ...}."""

from pathlib import Path

import pytest
from api_client import CSRF, make

from hyrule_progress.core.game import Game

MARKER = {'id': 'm1', 'x': 1, 'z': 2, 'title': 'Made up'}


def test_a_post_without_the_apps_header_is_refused(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.local.post('/api/lang', json={'lang': 'EUde'})

    assert (r.status_code, r.json()) == (403, {'error': 'forbidden'})
    assert app.state.settings.get('lang') is None


@pytest.mark.parametrize('path', ['/api/setup/rebuild', '/api/lang', '/api/quit', '/api/teleport', '/api/nothing'])
def test_other_devices_may_not_change_anything(tmp_path: Path, games: dict[str, Game], path: str):
    app = make(tmp_path, games)

    r = app.post(path, {'lang': 'EUde'}, client=app.remote)

    assert (r.status_code, r.json()) == (403, {'error': 'not available on other devices'})
    assert app.calls.quits == 0


def test_other_devices_save_markers_once_the_switch_is_on(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.post('/api/lan/markers', {'enabled': True})

    r = app.post('/api/markers', {'markers': [MARKER]}, client=app.remote)

    assert r.status_code == 200
    assert [m['title'] for m in r.json()['markers']] == ['Made up']


@pytest.mark.parametrize('path', ['/api/lan', '/api/update', '/api/game', '/api/window'])
def test_other_devices_read_only_what_the_phone_view_needs(tmp_path: Path, games: dict[str, Game], path: str):
    app = make(tmp_path, games)

    r = app.remote.get(path)

    assert (r.status_code, r.json()) == (403, {'error': 'not available on other devices'})


@pytest.mark.parametrize('body', [b'{not json', b'[1, 2]'])
def test_a_body_that_isnt_a_json_object_is_a_bad_request(tmp_path: Path, games: dict[str, Game], body: bytes):
    app = make(tmp_path, games)

    r = app.local.post('/api/lang', content=body, headers=CSRF)

    assert (r.status_code, r.json()) == (400, {'error': 'bad request'})


def test_a_post_without_a_body_is_an_empty_one(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.local.post('/api/focus', headers=CSRF)

    assert r.json() == {'ok': True, 'mode': 'browser'}


def test_an_unknown_post_is_not_found(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.post('/api/ping')

    assert (r.status_code, r.json()) == (404, {'error': 'not found'})


def test_a_refused_change_says_why(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.post('/api/lang', {'lang': 'XXxx'})

    assert (r.status_code, r.json()) == (400, {'error': 'Unknown language.'})


def test_a_save_that_cant_be_read_is_a_server_error(tmp_path: Path, games: dict[str, Game], monkeypatch):
    monkeypatch.setattr('hyrule_progress.core.saves.RETRY_WAIT_S', 0)
    app = make(tmp_path, games)
    app.set_up(slots={0: {'playtime': 5, 'broken': True}})

    r = app.local.get('/api/progress?slot=0')

    assert r.status_code == 500
    assert 'could not read slot 0' in r.json()['error']


def test_a_bad_slot_number_is_a_server_error(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up(slots={0: {'playtime': 5, 'found': 1}})

    r = app.local.get('/api/progress?slot=first')

    assert r.status_code == 500
    assert 'error' in r.json()


def test_answers_are_never_cached(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.local.get('/api/ping')

    assert r.headers['cache-control'] == 'no-store'
    assert r.headers['content-type'] == 'application/json'
