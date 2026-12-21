"""Breath of the Wild's Korok seeds (Static.smubin's KorokLocation list, each with its hidden Korok's save flag) and
each one's puzzle, from the placed actors whose signals lead to its hidden Korok. Made-up actors."""

from typing import Any

import pytest
from botw_romfs import crc
from botw_world import actor

from hyrule_progress.games.botw.koroks import KorokPuzzles, koroks
from hyrule_progress.games.botw.mapsections import Links


def puzzles(objs: list[dict], rails: dict | None = None) -> KorokPuzzles:
    return KorokPuzzles(Links(objs), objs, rails)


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

    assert puzzles([k, *objs])(k) == (kind, None)


def test_a_moving_light_flies_its_rail():
    k = korok(IsInvisibleKorok=True) | {'LinksToRail': [{'DestUnitHashId': 50}]}
    rail = {'RailPoints': [{'Translate': HERE}, {'Translate': [10.0, 0, 0]}]}

    assert puzzles([k], {50: rail})(k) == ('Moving light', {'loop': [pos(0), pos(10)]})
    assert puzzles([k])(k) == ('Moving light', None)


def pos(x: float) -> dict[str, float]:
    return {'x': x, 'y': 0, 'z': 0}


def test_a_race_runs_from_its_starting_block_to_the_goal():
    goal = actor('FldObj_KorokGoal_A_01', 2, [40.0, 0, 0], links=((KOROK, 'Create'), (3, 'Reference'), (99, 'Basic')))
    block = actor('FldObj_KorokStartingBlock_A_01', 3, [-40.0, 0, 0])

    assert puzzles([korok(), goal, block])(korok()) == ('Race to the goal', {'start': pos(-40), 'end': pos(40)})
    assert puzzles([korok(), goal])(korok()) == ('Race to the goal', None)


def test_a_flower_trail_of_one_flower_has_no_path():
    flower = actor('Obj_Plant_Korok_A_01', 2, HERE, links=((KOROK, 'Create'), (3, 'Basic'), (99, 'Create')))
    other = actor('Obj_Plant_Korok_A_02', 3, HERE, links=((2, 'Basic'),))

    assert puzzles([korok(), flower, other])(korok()) == ('Flower trail', False)


def xyz(x: float) -> dict[str, float]:
    return {'X': x, 'Y': 0.0, 'Z': 0.0}


def test_the_korok_seeds_with_a_save_flag_and_their_puzzle():
    lift = korok(IsHiddenKorokLiftAppear=True)
    static = {
        'KorokLocation': [
            {'Flag': f'Korok_{KOROK}', 'Translate': xyz(1)},
            {'Flag': 'Korok_7', 'Translate': xyz(2)},  # (no actor with that HashId: no puzzle)
            {'Flag': 'Korok_Gone', 'Translate': xyz(3)},  # (not in the save: left out)
            {'Translate': xyz(4)},
        ]
    }

    seeds = koroks(static, {f'Korok_{KOROK}', 'Korok_7'}, puzzles([lift]))

    assert seeds == [
        {'completion_hash': crc(f'Korok_{KOROK}'), 'position': pos(1), 'type': 'Lift the rock'},
        {'completion_hash': crc('Korok_7'), 'position': pos(2)},
    ]
