"""The map build's readings of the placed actors: how a chest is hidden and where a dragon's route begins. Made-up
actors."""

from typing import Any

import pytest
from botw_world import actor

from hyrule_progress.games.botw.build_mapdata import _strings, chest_hint, dragon_starts
from hyrule_progress.games.botw.mapsections import Links

HERE = [0.0, 0.0, 0.0]
CHEST = 1


def linked(unit: str, h: int) -> dict:
    """An actor that leads to the chest."""
    return actor(unit, h, [1.0, 0.0, 0.0], links=((CHEST, 'Create'),))


def chest(unit: str = 'TBox_Field_Wood', **params: Any) -> dict:
    return actor(unit, CHEST, HERE, **params)


HINTS = [
    ([actor('FldObj_EnemyLookout_A_01', 2, HERE, links=((CHEST, 'StackLink'),))], {}, 'lookout'),
    ([actor('FldObj_EnemyLookout_A_01', 2, HERE, links=((CHEST, 'Basic'),))], {}, None),
    ([actor('Npc_Other', 2, HERE, links=((CHEST, 'Freeze'),))], {}, 'ice'),
    ([linked('IceWall_A', 2)], {}, 'ice'),
    ([linked('LinkTagAnd', 2), actor('Animal_Dog_A', 3, HERE, links=((2, 'Basic'),))], {}, 'dog'),
    ([linked('WallCrack_A', 2)], {}, 'wall'),
    ([linked('Obj_RockBroken_A_01', 2)], {}, 'rocks'),
    ([], {'IsInGround': True}, 'buried'),
    ([], {}, None),
]


@pytest.mark.parametrize(('objs', 'params', 'hint'), HINTS)
def test_how_a_chest_is_hidden(objs: list[dict], params: dict, hint: str | None):
    c = chest(**params)

    assert chest_hint(c, Links([c, *objs])) == hint


def test_a_dlc_chest_without_reaction_is_not_dug_up():
    c = chest('TBox_Field_Wood_NoReaction', IsInGround=True)

    assert chest_hint(c, Links([c])) is None


def test_a_dragon_route_begins_where_no_other_piece_ends():
    a, b, c = [0.0, 10.0, 0.0], [100.0, 50.0, 0.0], [200.0, 20.0, 0.0]

    assert dragon_starts([[b, c], [a, b]]) == [a]
    assert dragon_starts([[a, b], [b, a]]) == [b]  # (a loop: from its highest point)


def test_strings_in_any_nesting():
    assert list(_strings({'a': ['Horn', {'b': 'Scale', 'c': 2}], 'd': 'Claw'})) == ['Horn', 'Scale', 'Claw']
