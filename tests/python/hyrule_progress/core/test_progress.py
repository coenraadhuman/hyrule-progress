"""What both games read the same way out of a save: the answer's parts, which objects are done, Link's position, the
levels of each outfit piece and the materials carried."""

from collections.abc import Mapping
from typing import Any

import pytest

from hyrule_progress.core import progress
from hyrule_progress.core.game import Assets

OUTFITS = [
    {
        'pieces': [
            {'id': 'hood', 'levels': [{'flag': 1, 'actor': 'Hood'}, {'flag': 2, 'actor': 'Hood_1'}]},
            {'id': 'boots', 'levels': [{'flag': 3, 'actor': 'Boots'}, {'flag': None, 'actor': 'Boots_1'}]},
            {'id': 'mask', 'levels': [{'flag': 4, 'actor': 'Mask'}]},
        ]
    }
]


def test_a_position_on_the_map_is_rounded():
    assert progress.position(1234.56, 150.04, -987.65) == {'x': 1234.6, 'y': 150.0, 'z': -987.6}


@pytest.mark.parametrize('xyz', [(0, 0, 0), (25000.0, 10.0, 10.0), (10.0, 10.0, float('nan'))])
def test_no_position_when_unset_or_off_the_map(xyz):
    assert progress.position(*xyz) is None


def test_a_piece_is_at_the_best_level_ever_had_or_carried():
    had = {1, 2, 3}.__contains__  # hood: both levels had; boots: the first; mask: never

    levels = progress.outfit_levels(OUTFITS, had, carried={'Hood', 'Boots_1'})

    assert levels == {'hood': [1, 0], 'boots': [1, 1], 'mask': [-1, -1]}


class MadeUpSave:
    """A save that says what it was asked about."""

    def info(self) -> dict[str, Any]:
        return {'version_id': 7, 'playtime': 60}

    def player(self) -> dict[str, float] | None:
        return {'x': 1.0, 'y': 2.0, 'z': 3.0}

    def done(self, map_data: Mapping[str, Any]) -> dict[str, list[bool]]:
        return {'shrine': [True] * len(map_data.get('shrines', []))}

    def found(self, map_data: Mapping[str, Any]) -> dict[str, list[bool]]:
        return {'shrine': [False] * len(map_data.get('shrines', []))}

    def quests(self, quests: dict[str, Any]) -> dict[str, list]:
        return {q['id']: ['done'] for q in quests['quests']}

    def outfits(self, sets: list[dict[str, Any]]) -> tuple[dict[str, list[int]], dict[str, int]]:
        return {'hood': [len(sets), 0]}, {'Item_Ore_A': 2}


def test_the_answer_has_what_the_save_says_of_each_part():
    assets = Assets(map_data={'shrines': [{}]}, quests={'quests': [{'id': 'q'}]}, outfits={'sets': OUTFITS})

    result = progress.read(MadeUpSave(), assets)

    assert result == {
        'version_id': 7,
        'playtime': 60,
        'player': {'x': 1.0, 'y': 2.0, 'z': 3.0},
        'done': {'shrine': [True]},
        'found': {'shrine': [False]},
        'quests': {'q': ['done']},
        'outfits': {'hood': [1, 0]},
        'materials': {'Item_Ore_A': 2},
    }


def test_no_quests_or_outfits_when_they_werent_built():
    result = progress.read(MadeUpSave(), Assets())

    assert result['done'] == {'shrine': []} and 'quests' not in result and 'outfits' not in result


def test_each_layer_is_done_by_its_own_rule():
    categories = {'shrine': ('shrines', 'set'), 'lynel': ('lynels', 'none'), 'tower': ('towers', 'set')}
    rules = {'set': lambda cat, obj: obj.get('flag') == 1, 'none': progress.nothing_to_do}
    map_data = {'shrines': [{'flag': 1}, {'flag': 0}, {}], 'lynels': [{'flag': 1}]}

    assert progress.layers(categories, map_data, rules) == {
        'shrine': [True, False, False],
        'lynel': [False],
        'tower': [],
    }


def test_materials_carried_add_up_by_name():
    carried = [('Item_Ore_A', 2), ('', 5), ('Item_Ore_A', 3), ('Item_Ore_B', 0), ('Item_Ore_C', -1)]

    assert progress.materials(carried) == {'Item_Ore_A': 5}
