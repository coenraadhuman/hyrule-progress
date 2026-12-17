"""The saves, the built map data and the page's own files."""

from pathlib import Path

import pytest
from api_client import App, make
from fake_games import FakeBotW

from hyrule_progress.core.api.files import static_folders
from hyrule_progress.core.game import Game

SLOTS = {0: {'playtime': 5, 'found': 2}, 1: {'playtime': 9, 'found': 1}}


def state_latest(app: App) -> int | None:
    return app.state.saves.latest_slot()


@pytest.mark.parametrize('path', ['/api/slots', '/api/progress'])
def test_saves_wait_for_the_setup(tmp_path: Path, games: dict[str, Game], path: str):
    app = make(tmp_path, games)

    r = app.local.get(path)

    assert (r.status_code, r.json()) == (409, {'error': 'setup required', 'setup': True})


def test_the_slots_and_the_save_folder(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    folder = app.set_up(slots=SLOTS)

    here = app.local.get('/api/slots').json()
    phone = app.remote.get('/api/slots').json()

    assert (here['latest'], [s['slot'] for s in here['slots']]) == (state_latest(app), [0, 1])
    assert here['save_dir'] == str(folder / 'saves')
    assert phone['save_dir'] is None
    assert here['job']['running'] is False


@pytest.mark.parametrize('query', ['', '?slot=latest'])
def test_progress_of_the_latest_save(tmp_path: Path, games: dict[str, Game], query: str):
    app = make(tmp_path, games)
    app.set_up(slots=SLOTS)

    progress = app.local.get(f'/api/progress{query}').json()

    assert progress['slot'] == state_latest(app)


def test_progress_of_a_chosen_slot(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up(slots=SLOTS)

    progress = app.remote.get('/api/progress?slot=1').json()

    assert (progress['slot'], progress['found'], progress['of']) == (1, 1, 3)


def test_no_save_yet(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up()

    r = app.local.get('/api/progress')

    assert (r.status_code, r.json()) == (404, {'error': 'no readable save yet'})


def test_the_built_map_data(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up()

    r = app.local.get('/data/map_data.json')

    assert r.json() == {'things': [1, 2, 3]}
    assert (r.headers['content-type'], r.headers['cache-control']) == ('application/json', 'no-cache')


@pytest.mark.parametrize(('path', 'error'), [('quests', 'quest list not built'), ('outfits', 'outfit list not built')])
def test_lists_not_built(tmp_path: Path, games: dict[str, Game], path: str, error: str):
    app = make(tmp_path, games)
    app.set_up()

    r = app.local.get(f'/data/{path}.json')

    assert (r.status_code, r.json()) == (404, {'error': error})


@pytest.mark.parametrize('path', ['quests', 'outfits'])
def test_lists_built(tmp_path: Path, games: dict[str, Game], path: str):
    app = make(tmp_path, games)
    app.set_up()
    (app.state.view.assets / f'{path}.json').write_text('{"made": "up"}')
    app.state.reload()

    assert app.local.get(f'/data/{path}.json').json() == {'made': 'up'}


def test_a_games_built_files_are_cached_by_the_browser(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up()

    r = app.local.get('/assets/botw/tiles/meta.json')

    assert r.json() == {}
    assert r.headers['cache-control'] == 'max-age=86400'


def test_assets_without_a_game_are_the_shown_games(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up()

    assert app.local.get('/assets/tiles/meta.json').json() == {}


@pytest.mark.parametrize('path', ['/assets/botw/nothing.webp', '/assets/botw/%2e%2e/config.json', '/nothing.js'])
def test_files_that_arent_there_or_outside_are_not_found(tmp_path: Path, games: dict[str, Game], path: str):
    app = make(tmp_path, games)
    app.set_up()

    assert app.local.get(path).status_code == 404


def test_the_page(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    for path in ('/', '/index.html'):
        r = app.remote.get(path)
        assert r.status_code == 200
        assert r.headers['content-type'] == 'text/html; charset=utf-8'
        assert '<html' in r.text.lower()


def test_the_pages_script_and_style(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    js = app.local.get('/app.js')
    css = app.local.get('/app.css')

    assert js.headers['content-type'] == 'text/javascript; charset=utf-8'
    assert css.headers['content-type'] == 'text/css; charset=utf-8'


def test_the_games_own_files_come_before_the_cores(tmp_path: Path, games: dict[str, Game]):
    web = tmp_path / 'botw-web'
    web.mkdir()
    (web / 'app.js').write_text("// the game's own")
    (web / 'game.js').write_text('// game')
    own = type('OwnWebBotW', (FakeBotW,), {'web': web})
    app = make(tmp_path, {**games, 'botw': own()})

    assert app.local.get('/app.js').text == "// the game's own"
    assert app.local.get('/game.js').text == '// game'


def test_granian_serves_each_games_built_files_from_its_folder(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    folders = static_folders(app.state)

    assert folders == {
        '/assets/botw': tmp_path / 'data' / 'games' / 'botw' / 'assets',
        '/assets/totk': tmp_path / 'data' / 'games' / 'totk' / 'assets',
    }


def test_only_the_built_lists_are_data(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up()

    r = app.local.get('/data/config.json')

    assert (r.status_code, r.json()) == (404, {'error': 'not found'})


def test_progress_and_slots_follow_a_new_save(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    folder = app.set_up(slots={0: {'playtime': 5, 'found': 1}})
    first = (app.local.get('/api/progress').json(), app.local.get('/api/slots').json())

    (folder / 'saves' / '0.sav').write_text('{"playtime": 60, "found": 3}')
    then = (app.local.get('/api/progress').json(), app.local.get('/api/slots').json())

    assert (first[0]['found'], first[1]['slots'][0]['playtime']) == (1, 5)
    assert (then[0]['found'], then[1]['slots'][0]['playtime']) == (3, 60)
