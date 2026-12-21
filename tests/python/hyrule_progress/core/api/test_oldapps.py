"""Settings -> the old app of the game shown (BotW Progress Map, TotK Progress Map): what it kept, importing from it and
exporting the markers back. On this PC only."""

import json
from pathlib import Path

from api_client import make
from fake_games import install

from hyrule_progress.core import usermarkers
from hyrule_progress.core.game import Game


def marker(mid: str) -> dict:
    return {'id': mid, 'x': 1.0, 'y': None, 'z': 2.0, 'color': 'red', 'icon': 'star', 'title': mid, 'note': ''}


def botw_progress_map(base: Path, cfg: dict, markers: list[dict]) -> Path:
    folder = base / 'BotWProgressMap'
    folder.mkdir(parents=True)
    (folder / 'config.json').write_text(json.dumps(cfg))
    usermarkers.save(folder / 'markers.json', markers)
    return folder


def test_no_old_apps_when_running_from_source_or_portable(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    assert app.local.get('/api/oldapp').json() == {'available': False}
    refused = app.post('/api/oldapp/import')
    assert (refused.status_code, 'only looked for in the installed app' in refused.json()['error']) == (400, True)


def test_what_the_old_app_of_the_game_shown_kept(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.old_apps = tmp_path / 'apps'
    folder = botw_progress_map(app.old_apps, {'install_dir': '/old'}, [marker('a')])

    st = app.local.get('/api/oldapp').json()

    assert st == {
        'available': True,
        'name': 'BotW Progress Map',
        'folder': str(folder),
        'found': True,
        'markers': 1,
        'settings': True,
    }


def test_importing_adds_the_markers_and_sets_the_game_up_from_the_old_settings(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.old_apps = tmp_path / 'apps'
    game_folder = install(tmp_path, 'botw')
    botw_progress_map(app.old_apps, {'install_dir': str(game_folder), 'ui': {'layer': 'shrines'}}, [marker('a')])

    done = app.post('/api/oldapp/import').json()

    assert done == {'ok': True, 'markers': 1, 'settings': True}
    assert [m['id'] for m in app.local.get('/api/markers').json()['markers']] == ['a']
    assert app.state.install is not None
    assert app.state.install['path'] == str(game_folder)
    assert app.state.settings['ui'] == {'layer': 'shrines'}


def test_importing_into_a_game_set_up_here_takes_only_the_markers(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    mine = app.set_up()
    app.old_apps = tmp_path / 'apps'
    botw_progress_map(app.old_apps, {'install_dir': '/old', 'ui': {'layer': 'shrines'}}, [marker('a')])

    done = app.post('/api/oldapp/import').json()

    assert done == {'ok': True, 'markers': 1, 'settings': False}
    assert app.state.settings['install_dir'] == str(mine)
    assert 'ui' not in app.state.settings


def test_exporting_gives_the_old_app_these_markers(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.old_apps = tmp_path / 'apps'
    app.post('/api/markers', {'markers': [marker('a'), marker('b')]})

    done = app.post('/api/oldapp/export').json()

    assert done == {'ok': True, 'markers': 2}
    assert [m['id'] for m in usermarkers.load(app.old_apps / 'BotWProgressMap' / 'markers.json')] == ['a', 'b']


def test_other_devices_cannot_see_or_use_the_old_apps(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.old_apps = tmp_path / 'apps'
    app.state.cfg['lan_markers'] = True

    assert app.remote.get('/api/oldapp').status_code == 403
    assert app.post('/api/oldapp/import', client=app.remote).status_code == 403
    assert app.post('/api/oldapp/export', client=app.remote).status_code == 403
