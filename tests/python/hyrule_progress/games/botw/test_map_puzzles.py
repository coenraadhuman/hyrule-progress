"""The map build's readings of the placed actors: each Korok's puzzle, how a chest is hidden, the points along a
rail and where a dragon's route begins. Made-up actors."""

from typing import Any

import pytest
from botw_world import actor
from game_files import msbt, text

from hyrule_progress.games.botw.build_mapdata import (
    KorokPuzzles,
    Text,
    _strings,
    chest_hint,
    dragon_starts,
    rail_points,
)

HERE = [0.0, 0.0, 0.0]
KOROK = 1


def korok(**params: Any) -> dict:
    return actor('Npc_HiddenKorokGround', KOROK, HERE, **params)


def linked(unit: str, h: int, **params: Any) -> dict:
    """An actor that leads to the Korok (or chest)."""
    return actor(unit, h, [1.0, 0.0, 0.0], links=((KOROK, 'Create'),), **params)


def watching(name: str) -> dict:
    return linked('ActorObserverTag', 9, ActorName=name)


PUZZLES = [
    ([linked('FldObj_KorokTarget_A_01', 2)], 'Shoot the balloon'),
    ([linked('FldObj_KorokTarget_A_01', 2), actor('FldObj_KorokPinwheel_A_01', 3, [5.0, 0, 0])], 'Pinwheel balloons'),
    ([linked('Obj_KorokPot_A_01', 2), actor('FldObj_KorokPinwheel_A_01', 3, [5.0, 0, 0])], 'Pinwheel acorns'),
    ([linked('LinkTagAnd', 2), actor('IceWall_A', 3, HERE, links=((2, 'Basic'),))], 'Melt the ice block'),
    ([watching('Obj_LiftRock_01')], 'Complete the rock circle'),
    ([watching('Item_Fruit_A'), actor('Obj_KorokPlate_A_01', 3, [10.0, 0, 0])], 'Offering plate'),
    ([watching('Item_Fruit_A'), actor('Obj_TreeApple_A_01', 3, [15.0, 0, 0])], 'Matching fruit trees'),
    ([watching('Item_Ore_A'), actor('Obj_TreeApple_A_01', 3, [15.0, 0, 0])], None),
    ([watching('Item_Fruit_A'), actor('Obj_TreeApple_A_01', 3, [200.0, 0, 0])], None),
    ([linked('Area', 2, Shape='Cylinder')], 'Dive into the lily pads'),
    ([linked('Area', 2, Shape='Box'), actor('Obj_Plant_KorokColor_A_01', 3, [15.0, 0, 0])], 'Flower patches in order'),
    ([linked('Area', 2, Shape='Box')], None),
    ([linked('Npc_Other', 2), linked('Npc_Other', 3, ignored=True)], None),
    ([linked('Area', 2)], 'Glowing light'),
    ([linked('Npc_Other', 2)], None),
    ([actor('Obj_Plant_IvyBurn_A_01', 2, HERE, links=((KOROK, 'CopyWaitRevival'),))], None),
]


@pytest.mark.parametrize(('objs', 'kind'), PUZZLES)
def test_a_korok_puzzle_by_what_leads_to_it(objs: list[dict], kind: str | None):
    appear = kind == 'Glowing light' or objs[0]['UnitConfigName'] == 'Npc_Other'
    k = korok(IsAppearCheck=True) if appear else korok()

    assert KorokPuzzles([k, *objs])(k) == (kind, None)


def test_a_moving_light_flies_its_rail():
    k = korok(IsInvisibleKorok=True) | {'LinksToRail': [{'DestUnitHashId': 50}]}
    rail = {'RailPoints': [{'Translate': HERE}, {'Translate': [10.0, 0, 0]}]}

    assert KorokPuzzles([k], {50: rail})(k) == ('Moving light', {'loop': [pos(0), pos(10)]})
    assert KorokPuzzles([k])(k) == ('Moving light', None)


def pos(x: float) -> dict[str, float]:
    return {'x': x, 'y': 0, 'z': 0}


def test_a_race_runs_from_its_starting_block_to_the_goal():
    goal = actor('FldObj_KorokGoal_A_01', 2, [40.0, 0, 0], links=((KOROK, 'Create'), (3, 'Reference'), (99, 'Basic')))
    block = actor('FldObj_KorokStartingBlock_A_01', 3, [-40.0, 0, 0])

    assert KorokPuzzles([korok(), goal, block])(korok()) == ('Race to the goal', {'start': pos(-40), 'end': pos(40)})
    assert KorokPuzzles([korok(), goal])(korok()) == ('Race to the goal', None)


def test_a_flower_trail_of_one_flower_has_no_path():
    flower = actor('Obj_Plant_Korok_A_01', 2, HERE, links=((KOROK, 'Create'), (3, 'Basic'), (99, 'Create')))
    other = actor('Obj_Plant_Korok_A_02', 3, HERE, links=((2, 'Basic'),))

    assert KorokPuzzles([korok(), flower, other])(korok()) == ('Flower trail', False)


CHEST = KOROK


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

    assert chest_hint(c, KorokPuzzles([c, *objs])) == hint


def test_a_dlc_chest_without_reaction_is_not_dug_up():
    c = chest('TBox_Field_Wood_NoReaction', IsInGround=True)

    assert chest_hint(c, KorokPuzzles([c])) is None


def point(x: float, *control: list[float]) -> dict:
    p: dict = {'Translate': [x, 0.0, 0.0]}
    if control:
        p['ControlPoints'] = list(control)
    return p


def test_rail_points_straight_closed_and_curved():
    assert rail_points({'RailPoints': [point(0)]}) is None
    assert rail_points({'RailPoints': [point(0), point(8)]}) == [pos(0), pos(8)]
    assert rail_points({'RailPoints': [point(0), point(8)], 'IsClosed': True}) == [pos(0), pos(8), pos(0)]
    curve = {'RailType': 'Bezier', 'RailPoints': [point(0, HERE, HERE), point(8, HERE, HERE)]}
    assert rail_points(curve, per=2) == [pos(0), pos(4), pos(8)]


def test_a_dragon_route_begins_where_no_other_piece_ends():
    a, b, c = [0.0, 10.0, 0.0], [100.0, 50.0, 0.0], [200.0, 20.0, 0.0]

    assert dragon_starts([[b, c], [a, b]]) == [a]
    assert dragon_starts([[a, b], [b, a]]) == [b]  # (a loop: from its highest point)


def test_strings_in_any_nesting():
    assert list(_strings({'a': ['Horn', {'b': 'Scale', 'c': 2}], 'd': 'Claw'})) == ['Horn', 'Scale', 'Claw']


def test_message_files_read_once_and_missing_ones_empty():
    texts = Text({'ActorType/Item': msbt({'Apple_Name': text('Apple')}), 'StaticMsg/Dungeon': b''})

    assert texts('ActorType/Item') is texts('ActorType/Item')
    assert texts('QuestMsg/QL_None') == {}
    assert texts.actors() == {'Apple_Name': 'Apple'}
