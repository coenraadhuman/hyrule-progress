"""Building quests.json from Tears of the Kingdom's game files: the adventure log's quests with their steps, where
each starts, what it needs first (the game's own logic) and quest series. Made-up files, laid out as the game's are."""

import json
from pathlib import Path
from typing import Any

import pytest
from totk_quest_files import AND, EXP, FIRST_STEP, GET, IS, NOT, OR, PAST, VALUE, quest_romfs

from hyrule_progress.games.totk import build_quests, gamefiles
from hyrule_progress.games.totk.gamehash import mmh3


@pytest.fixture
def romfs(tmp_path: Path) -> Path:
    return quest_romfs(tmp_path / 'romfs')


def built(romfs: Path, tmp_path: Path) -> tuple[dict[str, Any], list[str], str]:
    lines: list[str] = []
    summary = build_quests.build(gamefiles.Romfs(romfs), tmp_path / 'assets' / 'quests.json', 'USen', log=lines.append)
    data = json.loads((tmp_path / 'assets' / 'quests.json').read_text(encoding='utf-8'))
    return data, lines, summary


def test_the_adventure_logs_quests_in_its_order(romfs: Path, tmp_path: Path):
    data, _, summary = built(romfs, tmp_path)

    quests = {q['id']: q for q in data['quests']}
    assert [q['id'] for q in data['quests']] == ['Main_First', 'Shrine_Third', 'Mini_Fourth', 'Sub_Second', 'Sub_Later']
    assert [quests[q]['category'] for q in quests] == ['main', 'shrine', 'side_adventure', 'side_quest', 'side_quest']
    assert summary.startswith('5 quests -> ')
    assert summary.endswith("{'main': 1, 'shrine': 1, 'side_adventure': 1, 'side_quest': 2}")
    assert data['source'] == {
        'table': 'RSDB/Challenge.Product.110.rstbl.byml.zs',
        'messages': 'Mals/USen.Product.110.sarc.zs',
        'gamedata': 'GameData/GameDataList.Product.110.byml.zs',
    }


def test_a_quest_has_its_giver_region_and_steps(romfs: Path, tmp_path: Path):
    data, _, _ = built(romfs, tmp_path)

    first = data['quests'][0]
    assert (first['name'], first['giver'], first['region'], first['giver_actor']) == (
        'The First',
        'Hoz',
        'Lookout Landing',
        'Npc_Hoz000',
    )
    assert first['flag'] == FIRST_STEP
    assert first['sort'] == 1
    assert first['steps'] == [
        {'name': 'GoThere', 'hash': mmh3('GoThere'), 'text': 'Go there.\n\nNow.', 'points': [[1.0, 2, 3], [5, 6, 7]]},
        {'name': 'TalkAgain', 'hash': mmh3('TalkAgain'), 'text': '', 'points': [[5, 6, 7]]},
        {'name': 'Complete', 'hash': mmh3('Complete'), 'text': 'Done!', 'points': []},  # only in the text
    ]
    second = data['quests'][3]
    assert [s['name'] for s in second['steps']] == ['Find', 'Complete']
    assert data['quests'][1]['region'] == ''


def test_a_quest_starts_at_its_giver_else_its_first_step_with_a_place(romfs: Path, tmp_path: Path):
    data, lines, _ = built(romfs, tmp_path)

    starts = [q['start'] for q in data['quests']]
    assert starts == [
        {'points': [[1.0, 2, 3]], 'exact': True},
        {'points': [], 'exact': False},
        {'points': [], 'exact': False},
        {'points': [[10, 0, 10]], 'exact': False},
        {'points': [], 'exact': False},
    ]
    assert lines[-1] == 'starts: 1 exact, 1 approximate, 3 none; prerequisites: 4 (2 expressions); in a series: 1'


def test_what_a_quest_needs_comes_from_the_games_logic(romfs: Path, tmp_path: Path):
    data, _, _ = built(romfs, tmp_path)

    requires = {q['id']: q['requires'] for q in data['quests']}
    assert requires['Main_First'] == {
        'kind': 'exp',
        'hash': mmh3('Unlock_First'),
        'name': 'Unlock_First',
        'quests': ['Main_First'],
    }
    # Unlock_First was collected with Main_First already: the quests it checks are still found
    assert requires['Sub_Second']['quests'] == ['Main_First']
    assert requires['Shrine_Third'] == {'kind': 'bool', 'hash': mmh3('IsReady'), 'name': 'IsReady', 'quests': []}
    assert requires['Mini_Fourth']['kind'] == 'unknown'
    assert data['logic'] == {
        'exprs': {
            str(mmh3('Unlock_First')): [[PAST, FIRST_STEP], [VALUE, mmh3('Ready')], [GET, 1], [NOT],
                                        [IS, mmh3('Weather')], [VALUE, mmh3('Rain')], [AND]],
            str(mmh3('Unlock_Second')): [[GET, mmh3('IsUnlocked')], [IS, FIRST_STEP], [VALUE, mmh3('Complete')], [AND],
                                         [EXP, mmh3('Unlock_First')], [AND], [EXP, mmh3('Unlock_First')], [OR]],
        },
        'bools': {str(mmh3('IsUnlocked')): 0, str(mmh3('IsReady')): 1},
        'enums': {
            str(FIRST_STEP): {'order': [mmh3('Ready'), mmh3('Complete')], 'default': mmh3('Ready')},
            str(mmh3('Weather')): {'order': [mmh3('Sun'), mmh3('Rain')], 'default': None},
        },
    }  # fmt: skip


def test_a_characters_quests_next_to_each_other_are_a_series(romfs: Path, tmp_path: Path):
    data, _, _ = built(romfs, tmp_path)

    after = {q['id']: q.get('after') for q in data['quests']}
    assert after == {
        'Main_First': None,
        'Shrine_Third': None,
        'Mini_Fourth': None,
        'Sub_Second': 'Main_First',
        'Sub_Later': None,
    }
