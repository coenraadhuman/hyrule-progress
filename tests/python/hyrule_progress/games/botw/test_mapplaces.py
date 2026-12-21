"""Breath of the Wild's places from Static.smubin's location markers: shrines, towers, Divine Beasts, villages,
stables and Tech Labs, each once, and the named place nearest a spot. Made-up markers."""

from botw_map_files import marker
from botw_romfs import crc

from hyrule_progress.games.botw.mapplaces import Markers, nearest_place

PLACES = {'Shrine': 'Oman Au Shrine', 'Kakariko': 'Kakariko Village', 'Wind': 'Vah Medoh', 'Tower01': 'Tower One'}
FLAGS = {'Clear_Shrine', 'Location_Kakariko', 'Clear_RemainsWind', 'MapTower_01'}


def unsealed(_marker: dict) -> tuple[None, None]:
    return None, None


def markers(dlc: frozenset = frozenset()) -> Markers:
    return Markers(PLACES, {}, FLAGS, unsealed, dlc)


def static(*ms: dict) -> dict:
    return {'LocationMarker': list(ms)}


def test_each_save_flag_makes_one_entry_in_its_kind():
    found = markers().entries(
        static(
            marker('Shrine', 'Dungeon', [0.0, 0.0, 0.0]),
            marker('Shrine', 'Dungeon', [9.0, 0.0, 9.0]),
            marker(None, 'Dungeon', [0.0, 0.0, 0.0], 'Location_Nameless'),
            marker('Kakariko', 'Village', [1.0, 0.0, 1.0]),
        )
    )

    assert [s['position']['x'] for s in found['shrines']] == [0.0]
    assert [p['display_name'] for p in found['locations']] == ['Kakariko Village']
    assert found['locations'][0]['completion_hash'] == crc('Location_Kakariko')


def test_a_divine_beast_is_kept_once_however_many_markers_it_has():
    found = markers().entries(
        static(
            marker('Field', 'RemainsWind', [0.0, 0.0, 0.0], 'Location_Wind1'),
            marker('Field', 'RemainsWind', [5.0, 0.0, 0.0], 'Location_Wind2'),
        )
    )

    assert [(b['internal_name'], b['completion_hash']) for b in found['divine_beasts']] == [
        ('RemainsWind', crc('Clear_RemainsWind'))
    ]


def test_a_place_counts_only_with_its_own_save_flag():
    found = markers().entries(static(marker('Nowhere', 'Village', [0.0, 0.0, 0.0])))

    assert found['locations'] == []


def test_a_shrine_only_the_dlc_adds_is_marked():
    found = markers(dlc=frozenset({'Location_Shrine'})).entries(static(marker('Shrine', 'Dungeon', [0.0, 0.0, 0.0])))

    assert found['shrines'][0]['dlc'] is True


def test_shrines_and_towers_come_sorted_by_name():
    found = markers().entries(
        static(
            marker('Shrine2', 'Dungeon', [0.0, 0.0, 0.0]),
            marker('Shrine1', 'Dungeon', [0.0, 0.0, 0.0]),
            marker('Tower02', 'Tower', [0.0, 0.0, 0.0]),
            marker('Tower01', 'Tower', [0.0, 0.0, 0.0]),
        )
    )

    assert [s['internal_name'] for s in found['shrines']] == ['Shrine1', 'Shrine2']
    assert [t['completion_hash'] for t in found['towers']] == [crc('MapTower_01'), None]


def test_the_nearest_place_is_a_named_one_not_a_shrine_or_tower():
    near = nearest_place(
        static(
            marker('Shrine', 'Dungeon', [0.0, 0.0, 0.0]),
            marker('Tower01', 'Tower', [1.0, 0.0, 0.0]),
            marker('Kakariko', 'Village', [500.0, 0.0, 0.0]),
            marker('Unnamed', 'Village', [2.0, 0.0, 0.0]),
        ),
        PLACES,
    )

    assert near([0.0, 0.0, 0.0]) == 'Kakariko Village'


def test_no_nearest_place_without_named_places():
    assert nearest_place(static(), PLACES)([0.0, 0.0, 0.0]) is None
