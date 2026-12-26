"""Building map_data.json from Tears of the Kingdom's game files: places from the location index, Koroks and their
puzzles, bosses, chests by what they hold, and the rest of what the map shows. Made-up files, laid out as the game's
are."""

import json
from pathlib import Path
from typing import Any

import pytest
from totk_map_files import map_romfs

from hyrule_progress.games.totk import build_mapdata, gamefiles
from hyrule_progress.games.totk.gamehash import mmh3


@pytest.fixture
def romfs(tmp_path: Path) -> Path:
    return map_romfs(tmp_path / 'romfs')


def built(romfs: Path, tmp_path: Path) -> tuple[dict[str, Any], list[str], dict[str, list]]:
    lines: list[str] = []
    found = build_mapdata.build(gamefiles.Romfs(romfs), tmp_path / 'assets' / 'map_data.json', 'USen', log=lines.append)
    data = json.loads((tmp_path / 'assets' / 'map_data.json').read_text(encoding='utf-8'))
    assert found.map_data == data
    return data, lines, found.placed


def pos(x: float, y: float = 0) -> dict[str, float]:
    return {'x': x, 'y': y, 'z': 0}


def test_places_from_the_location_index(romfs: Path, tmp_path: Path):
    data, lines, _ = built(romfs, tmp_path)

    assert lines[-1] == f'map data: { {k: len(v) for k, v in data.items()} }'
    assert data['shrines'] == [{'internal_name': 'Dungeon001', 'display_name': 'Ukouh Shrine',
                                'completion_hash': mmh3('DungeonState.Dungeon001'), 'position': pos(100)}]  # fmt: skip
    assert data['lightroots'][0]['completion_hash'] == mmh3('ArrivalPointState.Lightroot001')
    assert (data['lightroots'][0]['metaball'], data['lit_spots']) == ([1.0, 1.0], [])  # no Depths mask settings
    assert [o['position']['x'] for o in data['caves']] == [200, 210, 220]
    chasms = [(o['internal_name'], o['position']['x']) for o in data['chasms']]
    assert chasms == [('DeepHole001', 230), ('Chasm001', 300)]
    assert [o['position']['x'] for o in data['wells']] == [400]
    assert data['skyview_towers'][0]['completion_hash'] == mmh3('IsOpenCannon.Tower01')
    assert [(o['display_name'], o.get('kind')) for o in data['locations']] == [
        ('Hateno Village', 'City'),
        ('Peak', 'SpotBigMountain'),
        ('DemonStatue_02', 'SpotBigStatue'),
        ('Device Dispenser', 'Dispenser'),
        ('Bargainer Statue', 'Marker'),
    ]
    assert data['locations'][3]['completion_hash'] == mmh3('RecycleBoxData.123.IsVisit')


def test_koroks_with_their_puzzle_and_route(romfs: Path, tmp_path: Path):
    data, _, _ = built(romfs, tmp_path)

    koroks = {k['internalHash']: k for k in data['hidden_koroks']}
    assert {h: k['type'] for h, k in koroks.items()} == {
        '0xb': 'Flower trail',
        '0xc': 'Acorn in a hole',
        '0xd': 'Race to the goal',
        '0xe': 'Land on the target',
        '0xf': 'Lift the rock',
        '0x10': 'Korok seed',
        '0x11': 'Hanging acorn',
        '0x12': 'Lift the rock',
    }
    assert koroks['0xb']['completion_hash'] == mmh3('IsAppearKorok.11')
    assert koroks['0xb']['path'] == {
        'flowers': [{'position': pos(900)}, {'position': pos(950)}, {'position': pos(990)}]
    }
    assert koroks['0xd']['path'] == {'start': pos(1250), 'end': pos(1205)}
    assert koroks['0xe']['path'] == {'start': pos(1250), 'end': pos(1320)}
    friends = {k['internalHash']: k for k in data['carry_koroks']}
    assert friends['0x15']['path'] == {'start': pos(1700), 'end': pos(1801)}
    assert 'path' not in friends['0x17']
    assert friends['0x15']['completion_hash'] == mmh3('KorokCarryProgress.21')


def test_bosses_lynels_and_signposts(romfs: Path, tmp_path: Path):
    data, _, _ = built(romfs, tmp_path)

    assert data['hinoxes'] == [
        {
            'completion_hash': mmh3('IsDefeatBossEnemy.40'),
            'position': pos(2000),
            'actor': 'Enemy_Giant_Junior',
            'display_name': 'Hinox',
            'subtitle': 'North Spring',
            'necklace': ['Rusty Sword', 'Wooden Bow'],
        },
        {
            'completion_hash': mmh3('IsDefeatBossEnemy.46'),
            'position': pos(2600),
            'actor': 'Enemy_Giant_Junior_KeyCrystal',
            'display_name': 'Hinox',
        },
    ]
    assert data['taluses'] == []
    assert [(o['display_name'], o['actor']) for o in data['lynels']] == [
        ('White-Maned Lynel', 'Enemy_Lynel_Senior'),
        ('Lynel', 'Enemy_Lynel_Dark_Boss'),
    ]
    assert data['addison_signposts'] == [{'guid_hash': '50', 'position': pos(4000)}]


def test_chests_by_what_they_hold(romfs: Path, tmp_path: Path):
    data, _, _ = built(romfs, tmp_path)

    assert data['sages_wills'] == [{'guid_hash': '60', 'position': pos(3000)}]
    assert data['old_maps'] == [{'completion_hash': mmh3('IsFindTreasureMap.Armor_001_Head'),
                                 'position': pos(3100), 'display_name': 'Old map (07)'}]  # fmt: skip
    assert data['yiga_schematics'][0]['completion_hash'] == mmh3(
        'ReadyMadeAutoBuilderDraft.Obj_AutoBuilderDraftAssassin_01.IsOwned'
    )
    assert data['armor_chests'] == [
        {'guid_hash': '63', 'position': pos(3300), 'drop': 'Armor_001_Head', 'display_name': 'Hylian Hood'},
        {'guid_hash': '66', 'position': pos(3600), 'drop': 'Armor_999_Head', 'display_name': 'Armor'},
    ]
    assert [(o['guid_hash'], o['display_name'], o.get('hint')) for o in data['treasure_chests']] == [
        ('64', 'Diamond', 'ice'),
        ('65', 'Treasure chest', None),
    ]


def test_bubbuls_tears_fairies_and_schema_stones(romfs: Path, tmp_path: Path):
    data, _, shops = built(romfs, tmp_path)

    assert [(o['internal_name'], o['position']['x']) for o in data['bubbuls']] == [
        ('Cave001', 205),
        ('Zora_Waterworks', 5000),
    ]
    assert data['bubbuls'][1]['display_name'] == 'Waterworks'
    assert [(o['display_name'], o['position']['x']) for o in data['dragon_tears']] == [
        ("Dragon's Tear 1", 610),
        ('The Second Tear', 660),
    ]
    fairy = {
        'display_name': 'Great Fairy Kaysa',
        'completion_hash': mmh3('IsAppear_DressFairy_01'),
        'position': pos(7000),
    }
    assert data['great_fairies'] == [fairy]
    assert [(o['completion_hash'], o['display_name'], o['position']) for o in data['schema_stones']] == [
        # where the Steward Construct who gives it stands, or where its quest starts
        (mmh3('ReadyMadeAutoBuilderDraft.Obj_AutoBuilderDraft_00.IsOwned'), 'Schema Stone: Hover', pos(9300, -400)),
        (mmh3('ReadyMadeAutoBuilderDraft.Obj_AutoBuilderDraft_01.IsOwned'), 'Schema Stone: Balloon', pos(9400)),
        (mmh3('ReadyMadeAutoBuilderDraft.Obj_AutoBuilderDraft_03.IsOwned'), 'Schema Stone: Cart', pos(9500, -400)),
    ]
    assert shops['Npc_Armor_Hateno001'] == [[700, 0, 0]]  # every character and statue who might sell
    assert not any(a.startswith(('Enemy_', 'TBox_')) for a in shops)
