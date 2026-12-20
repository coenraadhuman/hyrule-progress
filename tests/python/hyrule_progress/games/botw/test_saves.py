"""Breath of the Wild's saves, read against the built data: what is done and found, where Link is, the quests, the
outfits and the slot list."""

from pathlib import Path
from typing import Any

import pytest
from botw_saves import VERSION_ID, crc, game_data_sav, names, string, vector

from hyrule_progress.core.game import Assets
from hyrule_progress.games.botw import savefile
from hyrule_progress.games.botw.game import BotW


def map_data() -> dict[str, Any]:
    return {
        'shrines': [
            {'completion_hash': crc('Clear_Dungeon000'), 'found_hash': crc('Location_Dungeon000')},
            {'completion_hash': crc('Clear_Dungeon001'), 'found_hash': crc('Location_Dungeon001')},
            {'completion_hash': crc('Clear_Dungeon002')},
        ],
        'koroks': [{'completion_hash': crc('HiddenKorok_1')}, {'completion_hash': crc('HiddenKorok_2')}, {}],
        'lynels': [{'completion_hash': crc('Lynel_1')}],
        'cooking_pots': [{}],
    }


def test_a_save_says_what_is_done(tmp_path: Path):
    save = game_data_sav(
        tmp_path / 'game_data.sav',
        {
            'PlayReport_PlayTime': 3600,
            'Clear_Dungeon000': 1,
            'Location_Dungeon000': 1,
            'Location_Dungeon001': 1,
            'HiddenKorok_1': 1,
            'Lynel_1': 1,  # killed, but it comes back
        },
    )

    result = BotW().read_progress(save, Assets(map_data=map_data()))

    assert result['done']['shrine'] == [True, False, False]
    assert result['found']['shrine'] == [True, True, False]  # the page shows found only when not done
    assert result['done']['korok'] == [True, False, False]
    assert result['done']['lynel'] == [False]
    assert result['done']['cooking_pot'] == [False]
    assert result['done']['tower'] == []
    assert (result['playtime'], result['version_id']) == (3600, VERSION_ID)


def test_link_is_where_the_game_saved_on_the_map_of_hyrule(tmp_path: Path):
    position = {'PlayerSavePos': vector(100.04, 50, -2000), 'PlayerSavePosMapType': string('MainField')}
    save = game_data_sav(tmp_path / 'game_data.sav', position)

    assert BotW().read_progress(save, Assets(map_data={}))['player'] == {'x': 100.0, 'y': 50.0, 'z': -2000.0}


@pytest.mark.parametrize(
    'values',
    [
        {},
        {'PlayerSavePos': vector(100, 50, -2000), 'PlayerSavePosMapType': string('CDungeon')},  # inside a shrine
        {'PlayerSavePos': vector(0, 0, 0)},
        {'PlayerSavePos': [1, 2]},  # cut short
    ],
)
def test_no_position_when_link_isnt_on_the_map(tmp_path: Path, values: dict):
    save = game_data_sav(tmp_path / 'game_data.sav', values)

    assert BotW().read_progress(save, Assets(map_data={}))['player'] is None


def quest(qid: str, steps: list[str], ready: str | None = None) -> dict[str, Any]:
    return {
        'id': qid,
        'ready': crc(ready) if ready else None,
        'steps': [{'name': s, 'flag': crc(f'{qid}_{s}')} for s in steps] + [{'name': 'Talk', 'flag': None}],
    }


def test_quests_say_how_far_they_are(tmp_path: Path):
    quests = [
        quest('Done', ['Activated', 'Finish']),
        quest('Active', ['Activated', 'Find', 'Report']),
        quest('Ready', ['Activated', 'Finish'], ready='Ready_Ready'),
        quest('Locked', ['Activated', 'Finish'], ready='Locked_Ready'),
        quest('Open', ['Activated', 'Finish']),
        quest('Unknown', ['Activated'], ready='Unknown_Ready'),
    ]
    flags = {'Done_Activated': 1, 'Done_Finish': 1, 'Active_Activated': 1, 'Active_Find': 0, 'Active_Report': 0}
    flags |= {'Ready_Ready': 1, 'Ready_Activated': 0, 'Locked_Ready': 0, 'Locked_Activated': 0}
    flags |= {'Open_Activated': 0, 'Open_Finish': 0}
    save = game_data_sav(tmp_path / 'game_data.sav', flags)

    result = BotW().read_progress(save, Assets(map_data={}, quests={'quests': quests}))

    assert result['quests'] == {
        'Done': ['done', 'Finish', None, None],
        'Active': ['active', 'Activated', None, 'Find'],
        'Ready': ['available', 'Activated', True, None],
        'Locked': ['locked', 'Ready', False, None],
        'Open': ['available', 'Activated', True, None],
        'Unknown': ['locked', 'Ready', False, None],  # no step flag in the save, not ready either
    }


def piece(actor: str, levels: int) -> dict[str, Any]:
    actors = [actor] + [f'{actor}_{i}' for i in range(1, levels)]
    return {'id': actor, 'levels': [{'actor': a, 'flag': crc(f'IsGet_{a}')} for a in actors]}


def test_outfits_say_the_best_level_had_and_carried_and_the_materials_carried(tmp_path: Path):
    outfits = {'sets': [{'pieces': [piece('Armor_001_Head', 3), piece('Armor_002_Head', 1)]}]}
    inventory = ['Armor_001_Head', 'Item_Ore_A', 'Weapon_Sword_001', 'Item_Ore_A', 'Item_Ore_B', '']
    save = game_data_sav(
        tmp_path / 'game_data.sav',
        {
            'IsGet_Armor_001_Head': 1,
            'IsGet_Armor_001_Head_2': 1,
            'PorchItem': names(*inventory),
            'PorchItem_Value1': [1, 2, 30, 3, 0xFFFFFFFF],  # one count short: the last name has none
        },
    )

    result = BotW().read_progress(save, Assets(map_data={}, outfits=outfits))

    assert result['outfits'] == {'Armor_001_Head': [2, 0], 'Armor_002_Head': [-1, -1]}
    assert result['materials'] == {'Item_Ore_A': 5}  # no weapons, no unset counts


def test_the_slot_list_shows_version_and_play_time(tmp_path: Path):
    save = game_data_sav(tmp_path / 'game_data.sav', {'PlayReport_PlayTime': 42})

    assert BotW().save_info(save) == {'version_id': VERSION_ID, 'playtime': 42}


@pytest.mark.parametrize(
    'content',
    [
        b'',
        b'\x1b\x47\0\0\0\0\0\0\x01\0\0\0' + b'\0' * 16,  # no 0xFFFFFFFF
    ],
)
def test_what_isnt_a_game_data_sav_is_a_save_error(tmp_path: Path, content: bytes):
    (tmp_path / 'game_data.sav').write_bytes(content)

    with pytest.raises(savefile.SaveError):
        BotW().save_info(tmp_path / 'game_data.sav')


def test_a_save_cut_short_is_a_save_error(tmp_path: Path):
    save = game_data_sav(tmp_path / 'game_data.sav', {'PlayReport_PlayTime': 1}, filler=10)

    with pytest.raises(savefile.SaveError):
        BotW().read_progress(save, Assets(map_data={}))
