"""The Depths mask settings: each Lightroot's metaball scales and the extra lit spots, read from made-up graphics
settings laid out as the game's are."""

from pathlib import Path

from game_files import byml, sarc
from totk_romfs import game_romfs

from hyrule_progress.games.totk import depthsmask, gamefiles

PARAM = {
    'MinusFieldMapMaskParam': {
        'ArrivalPointMaskParam': [
            {'PlusMetaballScale': 1.0, 'MinusMetaballScale': 1.0},
            {'PlusMetaballScale': 1.5, 'MinusMetaballScale': 0.5},
            {},  # the game's own values: both 1
        ],
        'ExtendArrivalPointList': [
            {'LinkArrivalPointIndexList': [1, 2], 'Position': {'X': 300.0, 'Y': 0.0, 'Z': -40.0}, 'Radius': 4.0},
        ],
        'RadiusForPearlDark': 3.0,
    }
}


def romfs(folder: Path, param: dict | None = PARAM) -> gamefiles.Romfs:
    files = {} if param is None else {depthsmask.PACK: sarc({depthsmask.PARAM: byml(param)})}
    return gamefiles.Romfs(game_romfs(folder, files))


def lightroot(name: str) -> dict:
    return {'internal_name': name, 'position': {'x': 0, 'y': 0, 'z': 0}}


def test_each_lightroot_gets_the_scales_of_its_number(tmp_path: Path):
    data = {'lightroots': [lightroot('CheckPoint001'), lightroot('CheckPoint002'), lightroot('CheckPoint000')]}

    depthsmask.add(data, romfs(tmp_path))

    assert [o['metaball'] for o in data['lightroots']] == [[1.5, 0.5], [1.0, 1.0], [1.0, 1.0]]


def test_a_lightroot_without_a_number_or_settings_keeps_the_games_own_scales(tmp_path: Path):
    data = {'lightroots': [lightroot('Lightroot001'), lightroot('CheckPoint009')]}

    depthsmask.add(data, romfs(tmp_path))

    assert [o['metaball'] for o in data['lightroots']] == [[1.0, 1.0], [1.0, 1.0]]


def test_the_extra_spots_with_the_lightroots_that_light_them(tmp_path: Path):
    data = {'lightroots': []}

    depthsmask.add(data, romfs(tmp_path))

    assert data['lit_spots'] == [{'position': {'x': 300.0, 'y': 0.0, 'z': -40.0}, 'radius': 4.0,
                                  'lightroots': ['CheckPoint001', 'CheckPoint002']}]  # fmt: skip


def test_without_the_settings_nothing_is_lit_beyond_the_lightroots(tmp_path: Path):
    data = {'lightroots': [lightroot('CheckPoint001')]}

    depthsmask.add(data, romfs(tmp_path, None))

    assert data == {'lightroots': [{**lightroot('CheckPoint001'), 'metaball': [1.0, 1.0]}], 'lit_spots': []}
