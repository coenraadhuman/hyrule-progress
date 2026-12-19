"""Tears of the Kingdom's saves, read against the built data: what is done and found, where Link is, the outfits
and the slot list."""

import struct
from pathlib import Path
from typing import Any

import pytest
from totk_saves import VERSION_ID, names, numbers, progress_sav, vector

from hyrule_progress.core.game import Assets
from hyrule_progress.games.totk import savefile
from hyrule_progress.games.totk.completion import STATUS_CLEAR, STATUS_ENTER, STATUS_OPEN
from hyrule_progress.games.totk.game import TotK
from hyrule_progress.games.totk.gamehash import mmh3
from hyrule_progress.games.totk.savefile import PLAYTIME_HASH, TABLE_START

SHRINE_DONE, SHRINE_FOUND, SHRINE_NEW = mmh3('DungeonState.A'), mmh3('DungeonState.B'), mmh3('DungeonState.C')
KOROK = mmh3('IsAppearKorok.1')
WILL_GUID, CHEST_GUID = 1001, 1002


def map_data() -> dict[str, Any]:
    return {
        'shrines': [{'completion_hash': h} for h in (SHRINE_DONE, SHRINE_FOUND, SHRINE_NEW)],
        'hidden_koroks': [{'completion_hash': KOROK}, {'completion_hash': mmh3('IsAppearKorok.2')}],
        'lynels': [{'position': {}}],
        'sages_wills': [{'guid_hash': str(WILL_GUID)}, {'guid_hash': '7'}],
        'armor_chests': [
            {'guid_hash': str(CHEST_GUID)},
            {'guid_hash': '8', 'drop': 'Armor_1_Head'},
            {'guid_hash': '9', 'drop': 'Armor_2_Head'},
        ],
    }


def test_a_save_says_what_is_done(tmp_path: Path):
    save = progress_sav(
        tmp_path / 'progress.sav',
        {
            PLAYTIME_HASH: 3600,
            SHRINE_DONE: STATUS_CLEAR,
            SHRINE_FOUND: STATUS_ENTER,
            KOROK: 1,
            mmh3('IsGet.Armor_1_Head'): 1,  # had it, though its chest isn't in the GUID list
        },
        guids=(WILL_GUID, CHEST_GUID),
        blobs={mmh3('PlayerStatus.SavePos'): vector(100.04, 50, -2000)},
    )

    result = TotK().read_progress(save, Assets(map_data=map_data()))

    assert result['done']['shrine'] == [True, False, False]
    assert result['found']['shrine'] == [False, True, False]
    assert result['done']['hidden_korok'] == [True, False]
    assert result['done']['lynel'] == [False]  # not tracked: they come back
    assert result['done']['sages_will'] == [True, False]
    assert result['done']['armor_chest'] == [True, True, False]
    assert result['done']['cave'] == []
    assert result['player'] == {'x': 100.0, 'y': 50.0, 'z': -2000.0}
    assert (result['playtime'], result['version_id']) == (3600, VERSION_ID)
    assert 'quests' not in result and 'outfits' not in result


def test_stables_and_labs_count_once_visited_and_services_are_only_places(tmp_path: Path):
    visited = mmh3('IsVisitLocation.FaronHatago000')
    places = {
        'stables': [{'completion_hash': visited}, {'completion_hash': mmh3('IsVisitLocation.TabantaHatago')}],
        'tech_labs': [{'completion_hash': mmh3('IsVisitLocation.HatenoLabo')}],
        'horse_gods': [{'position': {}}],
        'goddess_statues': [{'position': {}}],
        'cooking_pots': [{'position': {}}, {'position': {}}],
    }
    save = progress_sav(tmp_path / 'progress.sav', {PLAYTIME_HASH: 1, visited: 1})

    done = TotK().read_progress(save, Assets(map_data=places))['done']

    assert (done['stable'], done['tech_lab']) == ([True, False], [False])
    assert (done['horse_god'], done['goddess_statue'], done['cooking_pot']) == ([False], [False], [False, False])


def test_lightroots_count_once_lit(tmp_path: Path):
    root = mmh3('ArrivalPointState.R')
    save = progress_sav(tmp_path / 'progress.sav', {root: STATUS_OPEN})

    result = TotK().read_progress(save, Assets(map_data={'lightroots': [{'completion_hash': root}]}))

    assert result['done']['lightroot'] == [True]


@pytest.mark.parametrize('position', [b'', vector(0, 0, 0), vector(1e6, 0, 0)])
def test_no_position_when_the_save_has_none(tmp_path: Path, position: bytes):
    blobs = {mmh3('PlayerStatus.SavePos'): position} if position else {}
    save = progress_sav(tmp_path / 'progress.sav', {}, blobs=blobs)

    assert TotK().read_progress(save, Assets(map_data={}))['player'] is None


def test_outfits_say_the_best_level_had_and_carried(tmp_path: Path):
    outfits = {
        'sets': [
            {
                'pieces': [
                    {
                        'id': 'Armor_1_Head',
                        'levels': [
                            {'actor': 'Armor_1_Head', 'flag': mmh3('IsGet.Armor_1_Head')},
                            {'actor': 'Armor_1_Head_1', 'flag': mmh3('IsGet.Armor_1_Head_1')},
                            {'actor': 'Armor_1_Head_2', 'flag': mmh3('IsGet.Armor_1_Head_2')},
                        ],
                    },
                    {'id': 'Armor_2_Head', 'levels': [{'actor': 'Armor_2_Head', 'flag': mmh3('IsGet.Armor_2_Head')}]},
                ]
            }
        ]
    }
    save = progress_sav(
        tmp_path / 'progress.sav',
        {mmh3('IsGet.Armor_1_Head'): 1, mmh3('IsGet.Armor_1_Head_2'): 1},
        blobs={
            mmh3('Pouch.Armor.Content.Name'): names('Armor_1_Head'),
            mmh3('Pouch.Material.Content.Name'): names('Item_Ore_A', '', 'Item_Ore_A', 'Item_Ore_B'),
            mmh3('Pouch.Material.Content.StockNum'): numbers(2, 5, 3, 0),
        },
    )

    result = TotK().read_progress(save, Assets(map_data={}, outfits=outfits))

    assert result['outfits'] == {'Armor_1_Head': [2, 0], 'Armor_2_Head': [-1, -1]}
    assert result['materials'] == {'Item_Ore_A': 5}


def test_an_inventory_past_the_end_of_the_save_is_empty(tmp_path: Path):
    save = progress_sav(
        tmp_path / 'progress.sav',
        {mmh3('Pouch.Armor.Content.Name'): 1 << 30, mmh3('Pouch.Material.Content.Name'): 0x28},
        blobs={mmh3('Pouch.Material.Content.StockNum'): numbers(1, 2, 3)[:4]},  # says 3, holds none
    )

    result = TotK().read_progress(save, Assets(map_data={}, outfits={'sets': []}))

    assert result['materials'] == {}


def test_the_slot_list_shows_version_and_play_time(tmp_path: Path):
    save = progress_sav(tmp_path / 'progress.sav', {PLAYTIME_HASH: 125})

    assert TotK().save_info(save) == {'version_id': VERSION_ID, 'playtime': 125}


@pytest.mark.parametrize('content', [b'', b'\x04\x03\x02\x01' + bytes(60), b'\x04\x03\x02\x01' + bytes(0x28)])
def test_what_isnt_a_progress_sav_is_a_save_error(tmp_path: Path, content: bytes):
    save = tmp_path / 'progress.sav'
    save.write_bytes(content)

    with pytest.raises(TotK.save_errors):
        TotK().save_info(save)


@pytest.mark.parametrize('table_end', [TABLE_START, 1 << 20])
def test_a_header_that_ends_the_table_outside_the_save_is_a_save_error(tmp_path: Path, table_end: int):
    save = progress_sav(tmp_path / 'progress.sav', {PLAYTIME_HASH: 1})
    save.write_bytes(save.read_bytes()[:8] + struct.pack('<I', table_end) + save.read_bytes()[12:])

    with pytest.raises(TotK.save_errors):
        TotK().save_info(save)


def test_the_guid_list_may_point_outside_the_save(tmp_path: Path):
    assert savefile.read_guids(b'\0' * 16, 64) == set()


def test_mmh3_matches_the_reference():
    # MurmurHash3 x86 32-bit reference values (seed 0)
    assert [mmh3(s) for s in ('', 'a', 'ab', 'abc', 'abcd', 'Hello, world!')] == [
        0,
        0x3C2569B2,
        0x9BBFD75F,
        0xB3DD93FA,
        0x43ED676A,
        0xC0363E43,
    ]
