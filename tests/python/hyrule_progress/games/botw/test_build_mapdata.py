"""Building map_data.json from Breath of the Wild's game files: places from Static.smubin's markers, Koroks and the
map's own names. Made-up files, laid out as the game's are (the placed actors: test_map_actors.py)."""

import botw_world as world
from botw_map_build import MapBuild, at
from botw_map_files import FLAGS, SECTION_A1, SECTION_B2
from botw_outfit_files import OUTFIT_ACTORS
from botw_quest_files import SETTERS
from botw_romfs import crc


def test_says_what_it_read_and_built(map_build: MapBuild):
    data, lines = map_build.data, map_build.lines

    assert lines[0] == f'map data: {len(FLAGS) + 1} save flags'  # (and one number)
    assert lines[1:11] == [f'map data: section {c} read' for c in 'ABCDEFGHIJ']
    placed = len(SECTION_A1) + len(SECTION_B2) + len(SETTERS) + len(world.DRAGONS) + len(OUTFIT_ACTORS)
    assert lines[11] == f'map data: {placed} placed actors'
    assert lines[-1].startswith('map data: koroks 4, shrines 7, towers 1, ')
    assert data['meta'] == {'lang': 'USen', 'built': data['meta']['built'], 'dlc': True}


def test_shrines_with_their_trial_and_what_seals_them(map_build: MapBuild):
    data = map_build.data

    shrines = {s['internal_name']: s for s in data['shrines']}
    assert shrines['Dungeon000'] == {
        'internal_name': 'Dungeon000',
        'display_name': 'Oman Au Shrine (marker)',
        'position': at(1000),
        'completion_hash': crc('Clear_Dungeon000'),
        'found_hash': crc('Location_Dungeon000'),
        'subtitle': 'Magnesis Trial',
    }
    seals = {k: (s.get('seal'), s.get('seal_quest')) for k, s in shrines.items()}
    assert seals == {
        'Dungeon000': (None, None),
        'Dungeon001': ('ice', None),
        'Dungeon002': ('sealed_quest', 'The Seal'),
        'Dungeon003': ('appears', 'Later On'),
        'Dungeon004': ('hidden', None),
        'Dungeon005': ('sealed', None),
        'Dungeon120': (None, None),
    }
    assert shrines['Dungeon120']['display_name'] == 'Ballad Shrine'
    assert shrines['Dungeon001']['found_hash'] is None


def test_towers_beasts_and_places_by_marker_icon(map_build: MapBuild):
    data = map_build.data

    assert data['towers'] == [
        {
            'internal_name': 'Tower01',
            'display_name': 'Tower One',
            'position': at(2000, z=2000),
            'completion_hash': crc('MapTower_01'),
        }
    ]
    assert data['divine_beasts'] == [
        {
            'internal_name': 'RemainsWind',
            'display_name': 'Vah Medoh',
            'position': at(2200, z=2000),
            'completion_hash': crc('Clear_RemainsWind'),
        }
    ]
    places = [(o['display_name'], o['kind'], o['completion_hash']) for o in data['locations']]
    assert places == [
        ('Kakariko Village', 'Village', crc('Location_Kakariko')),
        ('Hyrule', 'Kingdom', crc('Location_Hyrule')),
        ('Small Bridge', 'Detail', crc('Location_Bridge')),
        ('Lookout Point', 'Spot', crc('Location_Lookout')),
    ]
    assert [o['display_name'] for o in data['tech_labs']] == ['Hateno Tech Lab']
    assert [o['display_name'] for o in data['stables']] == ['Dueling Peaks Stable']


def test_koroks_with_their_puzzle(map_build: MapBuild):
    data = map_build.data

    koroks = {k['completion_hash']: k for k in data['koroks']}
    assert list(koroks) == [crc(f'Korok_{n}') for n in ('100', '101', '102', 'X')]
    assert koroks[crc('Korok_100')] == {
        'completion_hash': crc('Korok_100'),
        'position': at(8000, 50),
        'type': 'Lift the rock',
    }
    flowers = koroks[crc('Korok_101')]['path']['flowers']
    assert (koroks[crc('Korok_101')]['type'], [f['position']['x'] for f in flowers]) == (
        'Flower trail',
        [8110, 8120, 8130],
    )
    assert 'type' not in koroks[crc('Korok_102')]
    assert 'type' not in koroks[crc('Korok_X')]


def test_region_names_once_per_stretch(map_build: MapBuild):
    data = map_build.data

    assert data['region_names'] == [
        {'name': 'Lake Hylia', 'level': 2, 'kind': 'water', 'position': at(0, z=9000)},
        {'name': 'Lake Hylia', 'level': 2, 'kind': 'water', 'position': at(800, z=9000)},
        {'name': 'Hyrule Field', 'level': 4, 'kind': 'land', 'position': at(0, z=9200)},
    ]
