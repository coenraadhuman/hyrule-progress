"""Tears of the Kingdom's quests, read from a save: each quest's status and step, and the prerequisites the game's
own logic decides."""

from pathlib import Path
from typing import Any

import pytest
from totk_saves import progress_sav

from hyrule_progress.core.game import Assets
from hyrule_progress.games.totk import questlog
from hyrule_progress.games.totk.game import TotK
from hyrule_progress.games.totk.gamehash import mmh3


def quest(qid: str, steps: tuple[str, ...] = (), requires: dict | None = None) -> dict[str, Any]:
    return {
        'id': qid,
        'flag': mmh3(f'Step_{qid}'),
        'steps': [{'name': s, 'hash': mmh3(s)} for s in steps],
        'requires': requires,
    }


def test_quests_have_their_status_and_step(tmp_path: Path):
    unlocked, after = mmh3('IsUnlocked'), mmh3('AfterFirst')
    first = mmh3('Step_first')
    logic = {
        # AfterFirst: IsUnlocked AND Step_first == Complete
        'exprs': {str(after): [[0, unlocked], [1, first], [2, mmh3('Complete')], [3]]},
        'bools': {},
        'enums': {str(first): {'order': [], 'default': None}},
    }
    quests = [
        quest('first', steps=('GoThere',)),
        quest('ready'),
        quest('gated', requires={'kind': 'bool', 'hash': unlocked}),
        quest('chained', requires={'kind': 'exp', 'hash': after}),
        quest('odd', requires={'kind': 'unknown', 'hash': 1}),
        quest('locked'),
        quest('done'),
        quest('stepped', steps=('GoThere',)),
        quest('unknown_step'),
    ]
    save = progress_sav(
        tmp_path / 'progress.sav',
        {
            first: mmh3('Complete'),
            unlocked: 1,
            **{mmh3(f'Step_{q}'): mmh3('Ready') for q in ('ready', 'gated', 'chained', 'odd')},
            mmh3('Step_locked'): mmh3('NotReady'),
            mmh3('Step_done'): mmh3('Complete'),
            mmh3('Step_stepped'): mmh3('GoThere'),
            mmh3('Step_unknown_step'): 0x1234,
        },
    )

    result = TotK().read_progress(save, Assets(map_data={}, quests={'quests': quests, 'logic': logic}))

    assert result['quests'] == {
        'first': ['done', 'Complete', None],
        'ready': ['available', 'Ready', True],
        'gated': ['available', 'Ready', True],
        'chained': ['available', 'Ready', True],
        'odd': ['available', 'Ready', None],
        'locked': ['locked', 'NotReady', False],
        'done': ['done', 'Complete', None],
        'stepped': ['active', 'GoThere', None],
        'unknown_step': ['active', '0x00001234', None],
    }


@pytest.mark.parametrize(
    ('program', 'values', 'expected'),
    [
        ([[0, 1], [0, 2], [4]], {1: 0, 2: 1}, True),  # OR
        ([[0, 1], [5]], {1: 0}, True),  # NOT
        ([[0, 3]], {}, False),  # a flag at its default
        ([[0, 4]], {}, None),  # a flag the game data doesn't have
        ([[12, 5], [2, 20]], {5: 30}, True),  # enum past a value, by its order
        ([[12, 5], [2, 99]], {5: 30}, None),  # a value the enum doesn't have
        ([[1, 6], [2, 1]], {}, None),  # enum without a value or default
        ([[10, 77]], {}, None),  # another expression the data doesn't have
        ([[9]], {}, None),  # an opcode it doesn't know
        ([[2, 10]], {}, None),  # a value without an enum to compare
        ([[5]], {}, None),  # NOT of nothing
        ([[0, 3], [3]], {}, None),  # AND of one value
        ([], {}, None),
    ],
)
def test_quest_prerequisites_follow_the_games_logic(program: list, values: dict[int, int], expected: bool | None):
    logic = {
        'exprs': {'100': program},
        'bools': {'3': 0},
        'enums': {'5': {'order': [10, 20, 30], 'default': 10}},
    }

    assert questlog.QuestLog(values, logic).evaluate(100) is expected


def test_a_prerequisite_that_refers_to_itself_is_unknown():
    logic = {'exprs': {'100': [[10, 100]]}, 'bools': {}, 'enums': {}}

    assert questlog.QuestLog({}, logic).evaluate(100) is None
