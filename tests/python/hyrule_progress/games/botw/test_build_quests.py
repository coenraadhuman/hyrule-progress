"""Building quests.json from Breath of the Wild's game files: the adventure log's quests with their steps, the
flag that ends each step, where it points and where its goal really is. Made-up files, laid out as the game's are."""

import json
import shutil
import sys
from pathlib import Path

import pytest
from botw_romfs import crc

from hyrule_progress.games.botw import build_quests
from hyrule_progress.games.botw.gamefiles import Romfs
from hyrule_progress.games.botw.mapsections import placed_actors


def built(extracted: Path, tmp_path: Path, objs: list | None = None) -> tuple[dict[str, dict], list[str]]:
    lines: list[str] = []
    quests = build_quests.build(Romfs(extracted), tmp_path / 'quests.json', 'USen', log=lines.append, objs=objs)
    assert json.loads((tmp_path / 'quests.json').read_text(encoding='utf-8')) == {'lang': 'USen', 'quests': quests}
    return {q['id']: q for q in quests}, lines


def test_the_quests_in_the_adventure_log_main_first(extracted: Path, tmp_path: Path):
    quests, lines = built(extracted, tmp_path)

    order = [(q['id'], q['category'], q['sort']) for q in quests.values()]
    assert order == [
        ('Qst_Main', 'main', 3),
        ('Qst_Seal', 'side_quest', 0),
        ('Qst_Later', 'side_quest', 1),
        ('Qst_Many', 'side_quest', 6),
        ('Qst_Sign', 'side_quest', 7),
        ('Qst_Shrine', 'shrine', 5),
    ]
    assert lines == ["6 quests {'main': 1, 'side_quest': 4, 'shrine': 1}; starts: 1 exact, 1 approximate, 4 none"]


def test_the_dlcs_quests_are_marked(extracted: Path, tmp_path: Path):
    quests, _ = built(extracted, tmp_path)

    assert [qid for qid, q in quests.items() if q.get('dlc')] == ['Qst_Sign']


def test_without_the_dlc_its_quests_are_left_out(extracted: Path, tmp_path: Path):
    shutil.rmtree(extracted / 'aoc1')

    quests, _ = built(extracted, tmp_path)

    assert 'Qst_Sign' not in quests
    assert len(quests) == 5


def test_a_quest_with_its_giver_region_and_steps(extracted: Path, tmp_path: Path):
    quests, _ = built(extracted, tmp_path)

    main = quests['Qst_Main']
    assert {k: v for k, v in main.items() if k != 'steps'} == {
        'id': 'Qst_Main',
        'name': 'Main Quest',
        'category': 'main',
        'sort': 3,
        'giver': 'Impa',
        'region': 'Kakariko Village',
        'ready': crc('Qst_Main_Ready'),
        'start': {'points': [[100, 5, 100]], 'exact': True},
        'requires': None,
    }
    assert main['steps'][0] == {
        'name': 'Ready',
        'flag': crc('Qst_Main_Ready'),
        'text': 'Go\n\nnow',
        'points': [[100, 5, 100]],
    }
    assert [(s['name'], s['flag'], s['text']) for s in main['steps'][1:]] == [
        ('Find', crc('Qst_Main_Find'), 'Find it'),
        ('Report', crc('Qst_Main_Report'), ''),
        ('Back', None, ''),
        ('Wait', None, ''),
    ]


def test_a_step_goal_where_the_game_sets_its_flag(extracted: Path, tmp_path: Path):
    quests, _ = built(extracted, tmp_path)

    goals = {(q, s['name']): s.get('goal') for q in quests for s in quests[q]['steps']}
    assert goals[('Qst_Main', 'Find')] == [[500, 10, 500]]  # (no pin: where the flag is set)
    assert goals[('Qst_Main', 'Report')] == [[700, 10, 700]]  # (the flag it needs first)
    assert goals[('Qst_Main', 'Back')] is None  # (where its pin already is)
    assert goals[('Qst_Many', 'Go')] == [[1100, 10, 1100]]  # (two setters close together: one place)
    assert goals[('Qst_Many', 'Lost')] == [[1100, 10, 1100]]  # (not where a flag set in too many places is)
    assert goals[('Qst_Sign', 'Ready')] is None  # (where the quest starts)
    assert goals[('Qst_Sign', 'Go')] is None  # (set by logic outside the world)
    assert goals[('Qst_Shrine', 'Open')] == [[0, 0, 0]]  # (the shrine's marker: its last one)
    assert goals[('Qst_Shrine', 'Far')] is None


def test_what_a_quest_waits_for_another_quest_or_a_flag(extracted: Path, tmp_path: Path):
    quests, _ = built(extracted, tmp_path)

    requires = {q['id']: q['requires'] for q in quests.values()}
    assert requires['Qst_Many'] == {'kind': 'bool', 'name': 'Qst_Main_Find', 'quests': ['Qst_Main', 'Qst_Sign']}
    assert requires['Qst_Sign'] == {'kind': 'bool', 'name': 'Flag_Dlc', 'quests': []}  # (not a quest's step)
    assert requires['Qst_Seal']['quests'] == []  # (its own step)
    assert requires['Qst_Later']['quests'] == []  # (a quest that isn't in the adventure log)
    assert requires['Qst_Main'] is None


def test_where_a_quest_starts_without_one_giver_on_the_map(extracted: Path, tmp_path: Path):
    quests, _ = built(extracted, tmp_path)

    starts = {q['id']: (q['giver'], q['start']) for q in quests.values()}
    assert starts['Qst_Many'] == ('Crowd', {'points': [[50, 0, 50]], 'exact': False})
    assert starts['Qst_Shrine'] == ('', {'points': [], 'exact': False})
    assert starts['Qst_Sign'] == ('', {'points': [], 'exact': False})


def test_takes_the_placed_actors_it_is_given(extracted: Path, tmp_path: Path):
    objs = placed_actors(Romfs(extracted), log=lambda m: None)
    impa = [o for o in objs if o['UnitConfigName'] == 'Npc_Impa']

    quests, _ = built(extracted, tmp_path, objs=impa)

    assert quests['Qst_Main']['start']['exact']
    assert 'goal' not in quests['Qst_Main']['steps'][1]


def test_the_command_line(tmp_path: Path, extracted: Path, monkeypatch: pytest.MonkeyPatch):
    out = tmp_path / 'out' / 'quests.json'
    monkeypatch.setattr(sys, 'argv', ['build_quests', '--extracted', str(extracted), '--out', str(out)])
    build_quests.main()
    assert out.is_file()

    monkeypatch.setattr(sys, 'argv', ['build_quests', '--extracted', str(tmp_path)])
    with pytest.raises(SystemExit, match='no romfs inside'):
        build_quests.main()
