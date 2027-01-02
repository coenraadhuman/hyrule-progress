"""Tears of the Kingdom as the core sees it: one of the games, its language, its tiles and icons, its build."""

import json
from pathlib import Path
from typing import Any

import pytest

from hyrule_progress.core.game import BuildJob
from hyrule_progress.core.livereply import LIVE_PORT
from hyrule_progress.games import all_games
from hyrule_progress.games.totk import build_mapdata, game, gamelang, versions
from hyrule_progress.games.totk.game import TotK

TOTK = 'hyrule_progress.games.totk'  # its build modules, imported when a build asks for them


def test_totk_is_one_of_the_games():
    totk = all_games()['totk']

    assert isinstance(totk, TotK)
    assert totk.name == 'Tears of the Kingdom'
    live = totk.live_position({})
    assert live is not None
    assert live.port == LIVE_PORT  # (TotK Recomp's connection for map apps)
    assert totk.data_version == game.DATA_VERSION


def test_the_language_comes_from_totk_recomps_ini(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    (tmp_path / 'totk.ini').write_text('[video]\nlang = ja\n[language]\n; a comment\nvoice = en\nlang = "de-DE"\n')
    monkeypatch.setattr(gamelang, 'system_locale', lambda: 'fr_CA')

    assert TotK().game_language(str(tmp_path)) == 'EUde'
    assert TotK().game_language(str(tmp_path / 'none')) == 'USfr'
    assert TotK().game_language(None) == 'USfr'


def test_an_empty_language_setting_follows_the_system(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    (tmp_path / 'totk.ini').write_text('[language]\n')
    monkeypatch.setattr(gamelang, 'system_locale', lambda: None)

    assert gamelang.recomp_setting(tmp_path) == ''
    assert TotK().game_language(str(tmp_path)) == 'USen'


@pytest.mark.parametrize(
    ('tag', 'code'),
    [
        ('en-US', 'USen'),
        ('en_GB', 'EUen'),
        ('fr', 'EUfr'),
        ('es-419', 'USes'),
        ('es-ES', 'EUes'),
        ('pt-PT', 'USpt'),
        ('zh-Hant', 'TWzh'),
        ('zh_CN', 'CNzh'),
        ('nl-NL', 'EUnl'),
        ('ko', 'KRko'),
        ('xx-XX', None),
        ('', None),
    ],
)
def test_locales_map_to_the_games_languages(tag: str, code: str | None):
    assert gamelang.from_locale(tag) == code


def test_the_system_locale_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gamelang.os, 'name', 'posix')
    monkeypatch.setenv('LC_ALL', 'C')
    monkeypatch.delenv('LC_MESSAGES', raising=False)
    monkeypatch.setenv('LANG', 'nl_NL.UTF-8')
    assert gamelang.system_locale() == 'nl_NL'

    monkeypatch.setenv('LANG', '')
    assert gamelang.system_locale() is None


def test_map_and_icons_are_current_when_built_by_this_version(tmp_path: Path):
    totk = TotK()
    (tmp_path / 'tiles').mkdir()
    (tmp_path / 'gameicons').mkdir()
    assert not totk.tiles_current(tmp_path)
    assert not totk.icons_current(tmp_path)

    meta = {'version': versions.TILES_VERSION, 'lods': list(versions.LODS[:-1])}
    (tmp_path / 'tiles' / 'meta.json').write_text(json.dumps(meta))
    (tmp_path / 'gameicons' / 'meta.json').write_text(json.dumps({'version': versions.ICONS_VERSION}))
    assert not totk.tiles_current(tmp_path)  # the closest zoom level is still to be drawn
    assert totk.icons_current(tmp_path)

    (tmp_path / 'tiles' / 'meta.json').write_text(json.dumps({**meta, 'lods': list(versions.LODS)}))
    assert totk.tiles_current(tmp_path)


class Builders:
    """Stand-ins for the build_*.py modules and the game file reader: what each was asked to build."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, fail: tuple[str, ...] = ()):
        self.calls: list[tuple[str, Any]] = []
        self.args: dict[str, tuple] = {}
        self.fail = fail
        monkeypatch.setattr(f'{TOTK}.gamefiles.Romfs', lambda folder: f'romfs:{Path(folder).name}')
        monkeypatch.setattr(gamelang, 'available', lambda rf: ['EUde', 'USen'])
        monkeypatch.setattr(f'{TOTK}.maptiles.build_tiles', self.record('tiles'))
        monkeypatch.setattr('hyrule_progress.core.icons.save_all', self.record('icons'))
        monkeypatch.setattr(f'{TOTK}.build_mapdata.build', self.mapdata)
        monkeypatch.setattr(f'{TOTK}.build_quests.build', self.record('quests'))
        monkeypatch.setattr(f'{TOTK}.build_outfits.build', self.record('outfits'))
        self.found = build_mapdata.Found({'shrines': []}, {'Npc_Shop': [[0, 0, 0]]})

    def record(self, part: str):
        def build(*args: Any, **kwargs: Any) -> None:
            self.calls.append((part, kwargs.get('lang')))
            self.args[part] = args
            if part in self.fail:
                raise ValueError(f'no {part} in these files')
            progress = kwargs.get('progress')
            if progress:
                progress(1.0, 'drawn')

        return build

    def mapdata(self, romfs: Path, out: Path, *, lang: str, log: Any) -> build_mapdata.Found:
        self.calls.append(('mapdata', lang))
        log('found everything')
        out.write_text('{"shrines": []}')
        return self.found


def job(tmp_path: Path, lang: str = 'EUde', keep_tiles: bool = False) -> tuple[BuildJob, list[float]]:
    seen: list[float] = []
    (tmp_path / 'assets').mkdir(exist_ok=True)
    install = {'path': str(tmp_path / 'totk'), 'game': True}
    return BuildJob(install, tmp_path / 'assets', lang, lambda f, m: seen.append(f), keep_tiles), seen


def test_setup_builds_everything_in_the_chosen_language(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    builders = Builders(monkeypatch)
    build_job, seen = job(tmp_path)

    built = TotK().build(build_job)

    assert built.lang == 'EUde' and built.warnings == []
    assert [part for part, _ in builders.calls] == ['tiles', 'icons', 'mapdata', 'quests', 'outfits']
    assert {lang for part, lang in builders.calls if part != 'tiles' and part != 'icons'} == {'EUde'}
    assert seen == sorted(seen) and seen[-1] < 1


def test_the_outfits_are_built_from_what_the_map_data_build_found(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    builders = Builders(monkeypatch)

    TotK().build(job(tmp_path)[0])

    assert builders.args['outfits'][1] is builders.found


def test_a_language_the_files_dont_have_builds_in_english(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    Builders(monkeypatch)

    assert TotK().build(job(tmp_path, lang='JPja')[0]).lang == 'USen'


def test_an_update_keeps_the_tiles(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    builders = Builders(monkeypatch)

    TotK().build(job(tmp_path, keep_tiles=True)[0])

    assert 'tiles' not in [part for part, _ in builders.calls]


def test_the_map_still_builds_without_icons_quests_or_outfits(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    Builders(monkeypatch, fail=('icons', 'quests', 'outfits'))

    built = TotK().build(job(tmp_path)[0])

    assert built.warnings == [
        'Quest list not built: no quests in these files',
        'Outfit list not built: no outfits in these files',
    ]


def test_icons_are_built_from_the_install(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    builders = Builders(monkeypatch)

    TotK().build_icons({'path': str(tmp_path / 'totk')}, tmp_path / 'assets')

    assert builders.calls == [('icons', None)]


def test_the_install_and_saves_are_totk_recomps(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(game.install, 'recomp_last_install', lambda: None)
    monkeypatch.setattr('hyrule_progress.core.installs.search_bases', list)
    monkeypatch.delenv('TOTK_DIR', raising=False)
    (tmp_path / 'slot_01').mkdir()
    (tmp_path / 'slot_01' / 'progress.sav').write_bytes(b'')

    assert TotK().saves(tmp_path) == [(1, tmp_path / 'slot_01' / 'progress.sav')]
    assert TotK().inspect(tmp_path)['save_dir'] == str(tmp_path)
    assert TotK().detect_installs() == []
