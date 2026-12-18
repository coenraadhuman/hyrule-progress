"""Tears of the Kingdom's dragons, as Breath of the Wild has them: the route each flies, where it starts and the
parts it drops. Made-up files, laid out as the game's are."""

from pathlib import Path
from typing import Any

import pytest
from totk_map_files import map_romfs

from hyrule_progress.games.totk import build_mapdata, gamefiles
from hyrule_progress.games.totk.dragons import drops
from hyrule_progress.games.totk.gamedata import GameData


@pytest.fixture(scope='module')
def data(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    folder = tmp_path_factory.mktemp('dragons')
    return build_mapdata.build(
        gamefiles.Romfs(map_romfs(folder / 'romfs')), folder / 'map_data.json', log=lambda m: None
    ).map_data


def test_a_dragon_with_a_route_of_its_own_is_shown_on_the_surface_where_it_starts(data: dict[str, Any]):
    assert data['dragons'] == [
        {
            'display_name': 'Fire Dragon',
            'actor': 'Enemy_Dragon_Fire',
            'kind': 'Fire',
            'position': {'x': 9000, 'y': 300, 'z': 0},
            'layer': 'surface',
            'drops': ["Fire Dragon's Claw", "Fire Dragon's Horn"],
            'route': [[[9000, 0], [9100, 0], [9200, 0], [9000, 0]]],
        }
    ]


def test_a_dragon_whose_files_differ_drops_nothing(tmp_path: Path):
    rf = gamefiles.Romfs(map_romfs(tmp_path / 'romfs'))

    assert drops(rf, GameData(rf, 'USen'), 'Enemy_Dragon_Ice') == []
