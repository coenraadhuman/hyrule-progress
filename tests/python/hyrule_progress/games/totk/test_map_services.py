"""Tears of the Kingdom's stables, Tech Labs, Malanya, Goddess Statues and cooking pots, as Breath of the Wild has
them: from the location index and the placed actors. Made-up files, laid out as the game's are."""

from typing import Any

import pytest
from totk_map_files import map_romfs

from hyrule_progress.games.totk import build_mapdata, gamefiles
from hyrule_progress.games.totk.gamehash import mmh3


@pytest.fixture(scope='module')
def data(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    folder = tmp_path_factory.mktemp('services')
    found = build_mapdata.build(
        gamefiles.Romfs(map_romfs(folder / 'romfs')), folder / 'map_data.json', log=lambda m: None
    )
    return found.map_data


def pos(x: float) -> dict[str, float]:
    return {'x': x, 'y': 0, 'z': 0}


def test_stables_and_tech_labs_have_their_own_layer(data: dict[str, Any]):
    assert data['stables'] == [
        {
            'display_name': 'Dueling Peaks Stable',
            'completion_hash': mmh3('IsVisitLocation.FaronHatago000'),
            'position': pos(7500),
            'kind': 'Stable',
        }
    ]
    labs = [(o['display_name'], o['completion_hash'], o['position']) for o in data['tech_labs']]
    assert labs == [
        ('Hateno Ancient Tech Lab', mmh3('IsVisitLocation.HatenoLabo'), pos(7600)),
        ('AncientLabo', mmh3('IsVisitLocation.AncientLabo'), pos(7700)),
    ]
    assert not {'Dueling Peaks Stable', 'Hateno Ancient Tech Lab'} & {o['display_name'] for o in data['locations']}


def test_malanya_where_she_waits(data: dict[str, Any]):
    assert data['horse_gods'] == [{'display_name': 'Malanya', 'actor': 'HorseGod001', 'position': pos(8000)}]


def test_goddess_statues_and_cooking_pots_lit_or_not(data: dict[str, Any]):
    assert data['goddess_statues'] == [{'position': pos(7520), 'subtitle': 'Dueling Peaks Stable'}]
    assert data['cooking_pots'] == [{'position': pos(8500)}, {'position': pos(8600)}]
