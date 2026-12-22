"""Another device (the phone view) looks at the game it picked, whichever this PC shows: its own cookie says which,
and it only ever reads (and saves markers, when allowed) that game's files. This PC's page ignores the cookie."""

import json
from pathlib import Path

import pytest
from api_client import App, make
from starlette.testclient import TestClient

from hyrule_progress.core.api.context import GAME_COOKIE
from hyrule_progress.core.api.push import OTHER_GAME_S, Watch
from hyrule_progress.core.game import Game

SAME_SITE = {'origin': 'http://testserver'}


@pytest.fixture
def app(tmp_path: Path, games: dict[str, Game]) -> App:
    """Both games set up, with different saves; this PC shows TotK."""
    app = make(tmp_path, games)
    app.set_up('botw', slots={0: {'playtime': 5, 'found': 2}})
    app.set_up('totk', slots={0: {'playtime': 7, 'found': 1}, 1: {'playtime': 9, 'found': 3}})
    return app


def looking_at(client: TestClient, game_id: str) -> TestClient:
    client.cookies.set(GAME_COOKIE, game_id)
    return client


def slots_of(client: TestClient) -> list[int]:
    return [s['slot'] for s in client.get('/api/slots').json()['slots']]


def test_the_phone_reads_the_saves_of_the_game_it_looks_at(app: App):
    phone = looking_at(app.remote, 'botw')

    assert slots_of(phone) == [0]
    assert phone.get('/api/progress').json()['found'] == 2
    assert slots_of(app.local) == [0, 1]


def test_the_game_list_says_which_game_the_phone_looks_at(app: App):
    def shown(client: TestClient) -> list[str]:
        return [g['id'] for g in client.get('/api/games').json()['games'] if g['shown']]

    assert shown(looking_at(app.remote, 'botw')) == ['botw']
    assert shown(app.local) == ['totk']


def test_the_phone_is_told_its_game_and_whether_it_is_set_up(app: App):
    setup = looking_at(app.remote, 'botw').get('/api/setup').json()

    assert (setup['game']['id'], setup['ready']) == ('botw', True)


def test_the_map_data_is_the_phone_games(app: App, tmp_path: Path):
    (tmp_path / 'data/games/botw/assets/map_data.json').write_text(json.dumps({'things': ['botw']}))

    assert looking_at(app.remote, 'botw').get('/data/map_data.json').json() == {'things': ['botw']}


def test_the_page_gets_the_phone_games_own_part_and_words(
    app: App, games: dict[str, Game], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    web = tmp_path / 'botw-web'
    (web / 'i18n').mkdir(parents=True)
    (web / 'game.js').write_text('// botw')
    (web / 'i18n' / 'USen.json').write_text(json.dumps({'cat.korok': 'Korok seeds'}))
    monkeypatch.setattr(games['botw'], 'web', web)
    phone = looking_at(app.remote, 'botw')

    assert phone.get('/game.js').text == '// botw'
    assert phone.get('/api/i18n').json()['strings']['cat.korok'] == 'Korok seeds'


def test_markers_are_the_phone_games(app: App):
    app.post('/api/markers', {'markers': [{'id': 'm1', 'x': 1, 'z': 2, 'title': 'TotK spot'}]})

    assert looking_at(app.remote, 'botw').get('/api/markers').json()['markers'] == []
    assert [m['id'] for m in looking_at(app.remote, 'totk').get('/api/markers').json()['markers']] == ['m1']


def test_markers_saved_from_the_phone_go_to_its_game(app: App):
    app.post('/api/lan/markers', {'enabled': True})
    phone = looking_at(app.remote, 'botw')

    app.post('/api/markers', {'markers': [{'id': 'b1', 'x': 1, 'z': 2, 'title': 'BotW spot'}]}, phone)

    assert [m['id'] for m in phone.get('/api/markers').json()['markers']] == ['b1']
    assert app.local.get('/api/markers').json()['markers'] == []


def test_the_push_channel_sends_the_phone_games_saves(app: App):
    with looking_at(app.remote, 'botw').websocket_connect('/ws', headers=SAME_SITE) as ws:
        sent = [ws.receive_json() for _ in range(3)]

    assert [s['slot'] for s in sent[1]['slots']] == [0]


@pytest.mark.parametrize('cookie', ['botw', 'zelda2'])
def test_this_pc_and_an_unknown_game_get_the_game_shown(app: App, cookie: str):
    pc = looking_at(app.local, cookie)
    phone = looking_at(app.remote, 'zelda2')

    assert slots_of(pc) == [0, 1]
    assert slots_of(phone) == [0, 1]


def test_the_game_the_phone_looks_at_is_watched_every_few_seconds(app: App):
    botw = app.state.view_for('botw')
    watch = Watch(app.state, botw)
    watch.start({'live': '1'})
    watch.changes()

    assert botw.save_dir is not None
    (botw.save_dir / '0.sav').write_text('{"playtime": 60, "found": 3}')

    assert watch.interval() == OTHER_GAME_S
    assert [m['type'] for m in watch.changes()] == ['slots', 'progress']
