"""The two apps Hyrule Progress is made from (BotW Progress Map, TotK Progress Map): on first start their settings,
markers and built data are copied, their own folders left as they were; later, Settings imports from them and exports
the markers back. Made-up folders."""

import json
import shutil
from pathlib import Path

import pytest

from hyrule_progress.core import usermarkers
from hyrule_progress.core.oldapps import OldApp, adopt

BOTW_SETTINGS = {
    'install_dir': '/games/botw',
    'lang': 'EUde',
    'ui': {'layer': 'shrines'},
    'game_exe': 'botw.exe',
    'savagewind_control_port': 4321,
}
TOTK_SETTINGS = {'install_dir': '/games/totk', 'lang': 'EUfr', 'ui': {'layer': 'lightroots'}}


def old_app(base: Path, name: str, cfg: dict) -> Path:
    folder = base / name
    (folder / 'assets' / 'tiles').mkdir(parents=True)
    (folder / 'assets' / 'tiles' / 'meta.json').write_text('{"version": 2}')
    (folder / 'config.json').write_text(json.dumps(cfg))
    return folder


def config(data: Path) -> dict:
    return json.loads((data / 'config.json').read_text())


def test_copies_breath_of_the_wilds_settings_markers_and_built_data(tmp_path: Path):
    data = tmp_path / 'HyruleProgress'
    old = old_app(tmp_path, 'BotWProgressMap', {**BOTW_SETTINGS, 'lan': True, 'lan_markers': True})
    (old / 'markers.json').write_text('[{"id": "m1"}]')

    notes = adopt(data, tmp_path)

    assert notes == [f'copied settings, markers.json, assets from {old}']
    assert config(data) == {'game': 'botw', 'games': {'botw': BOTW_SETTINGS}, 'lan': True, 'lan_markers': True}
    assert (data / 'games' / 'botw' / 'markers.json').read_text() == '[{"id": "m1"}]'
    assert (data / 'games' / 'botw' / 'assets' / 'tiles' / 'meta.json').read_text() == '{"version": 2}'
    assert sorted(p.name for p in old.iterdir()) == ['assets', 'config.json', 'markers.json']  # (left as it was)


def test_copies_only_the_settings_of_tears_of_the_kingdom(tmp_path: Path):
    data = tmp_path / 'HyruleProgress'
    old = old_app(tmp_path, 'TotKProgressMap', {**TOTK_SETTINGS, 'update_check': False})

    notes = adopt(data, tmp_path)

    assert notes == [f'copied settings from {old}']
    assert config(data) == {'game': 'totk', 'games': {'totk': TOTK_SETTINGS}, 'update_check': False}
    assert not (data / 'games').exists()  # (its map tiles are drawn differently now: rebuilt)


def test_both_apps_with_breath_of_the_wild_shown_first(tmp_path: Path):
    data = tmp_path / 'HyruleProgress'
    old_app(tmp_path, 'BotWProgressMap', {**BOTW_SETTINGS, 'update_check': True})
    old_app(tmp_path, 'TotKProgressMap', {**TOTK_SETTINGS, 'update_check': False, 'lan': True})

    adopt(data, tmp_path)

    assert config(data) == {
        'game': 'botw',
        'games': {'botw': BOTW_SETTINGS, 'totk': TOTK_SETTINGS},
        'update_check': True,
        'lan': True,
    }


def test_nothing_once_hyrule_progress_has_settings_of_its_own(tmp_path: Path):
    data = tmp_path / 'HyruleProgress'
    data.mkdir()
    (data / 'config.json').write_text('{"game": "totk"}')
    old_app(tmp_path, 'BotWProgressMap', BOTW_SETTINGS)

    assert adopt(data, tmp_path) == []
    assert config(data) == {'game': 'totk'}
    assert not (data / 'games').exists()


def test_nothing_without_the_old_apps(tmp_path: Path):
    data = tmp_path / 'HyruleProgress'
    (tmp_path / 'BotWProgressMap').mkdir()  # (never set up: no settings)

    assert adopt(data, tmp_path) == []
    assert not data.exists()


def test_what_cannot_be_copied_is_left_out_whole(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data = tmp_path / 'HyruleProgress'
    old = old_app(tmp_path, 'BotWProgressMap', BOTW_SETTINGS)
    (old / 'markers.json').write_text('[]')

    def disk_full(src: Path, dst: Path) -> None:
        (Path(dst) / 'tiles').mkdir(parents=True)
        raise OSError('disk full')

    monkeypatch.setattr(shutil, 'copytree', disk_full)

    notes = adopt(data, tmp_path)

    assert notes == [f'copied settings, markers.json from {old}; could not copy {old / "assets"} (disk full)']
    assert sorted(p.name for p in (data / 'games' / 'botw').iterdir()) == ['markers.json']
    assert config(data)['games'] == {'botw': BOTW_SETTINGS}


def marker(mid: str) -> dict:
    return {'id': mid, 'x': 1.0, 'y': None, 'z': 2.0, 'color': 'red', 'icon': 'star', 'title': mid, 'note': ''}


def test_what_settings_shows_of_breath_of_the_wilds_old_app(tmp_path: Path):
    old = old_app(tmp_path, 'BotWProgressMap', BOTW_SETTINGS)
    usermarkers.save(old / 'markers.json', [marker('a'), marker('b')])
    app = OldApp(tmp_path, 'botw')

    assert app.status({}) == {
        'name': 'BotW Progress Map',
        'folder': str(old),
        'found': True,
        'markers': 2,
        'settings': True,
    }
    assert app.status({'install_dir': '/here'})['settings'] is False  # (set up here already: its own settings stay)


def test_what_settings_shows_when_the_old_app_is_not_there(tmp_path: Path):
    assert OldApp(tmp_path, 'botw').status({}) == {
        'name': 'BotW Progress Map',
        'folder': str(tmp_path / 'BotWProgressMap'),
        'found': False,
        'markers': 0,
        'settings': False,
    }
    assert OldApp(tmp_path, 'totk').status({})['markers'] is None  # (TotK Progress Map has no markers)


def test_the_settings_to_import_only_for_a_game_not_set_up_here(tmp_path: Path):
    old_app(tmp_path, 'TotKProgressMap', {**TOTK_SETTINGS, 'lan': True})
    app = OldApp(tmp_path, 'totk')

    assert app.settings_for({}) == TOTK_SETTINGS
    assert app.settings_for({'install_dir': '/here'}) == {}


def test_importing_adds_the_old_apps_markers_to_these(tmp_path: Path):
    old = old_app(tmp_path, 'BotWProgressMap', BOTW_SETTINGS)
    usermarkers.save(old / 'markers.json', [marker('a'), marker('b')])
    mine = tmp_path / 'HyruleProgress' / 'games' / 'botw' / 'markers.json'
    usermarkers.save(mine, [marker('b'), marker('c')])

    assert OldApp(tmp_path, 'botw').take_markers(mine) == 1
    assert [m['id'] for m in usermarkers.load(mine)] == ['b', 'c', 'a']


def test_exporting_adds_these_markers_to_the_old_apps(tmp_path: Path):
    mine = tmp_path / 'HyruleProgress' / 'games' / 'botw' / 'markers.json'
    usermarkers.save(mine, [marker('a')])

    assert OldApp(tmp_path, 'botw').give_markers(mine) == 1  # (its folder made, for when it's put back)
    assert usermarkers.load(tmp_path / 'BotWProgressMap' / 'markers.json') == [marker('a')]
    assert OldApp(tmp_path, 'botw').give_markers(mine) == 0


def test_tears_of_the_kingdoms_old_app_has_no_markers_to_move(tmp_path: Path):
    mine = tmp_path / 'markers.json'
    usermarkers.save(mine, [marker('a')])
    app = OldApp(tmp_path, 'totk')

    assert (app.take_markers(mine), app.give_markers(mine)) == (0, 0)
    assert not (tmp_path / 'TotKProgressMap').exists()
