"""On first start, the settings, markers and built data of the two apps Hyrule Progress is made from (BotW Progress Map,
TotK Progress Map) are copied, and their own folders left as they were. Made-up folders."""

import json
import shutil
from pathlib import Path

import pytest

from hyrule_progress.core.oldapps import adopt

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
