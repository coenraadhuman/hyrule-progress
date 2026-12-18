"""How a Tears of the Kingdom chest is hidden or kept, from its kind and the links between placed actors. Made-up
actors, linked as the game's are."""

from typing import Any

import pytest

from hyrule_progress.games.totk.chesthints import ChestHints


def actor(gyaml: str, h: int, *links: tuple[str, int]) -> dict[str, Any]:
    return {'Gyaml': gyaml, 'Hash': h, 'Links': [{'Name': name, 'Dst': dst} for name, dst in links]}


def hint_of(chest: str, *others: dict[str, Any], links: tuple[tuple[str, int], ...] = ()) -> str | None:
    hints, entry = ChestHints(), {}
    for a in (actor(chest, 1, *links), *others):
        hints.note(a)
    hints.chest(1, chest, entry)
    hints.apply()
    return entry.get('hint')


@pytest.mark.parametrize(
    ('linker', 'link', 'hint'),
    [
        ('IceWall', 'FrozenInIce', 'ice'),
        ('Enemy_Zonau_BlockMaster_Middle', 'ActorHold', 'construct'),
        ('DgnObj_ElectricFragmentsSand_A', 'BuriedInSandPile', 'sand'),
        ('FldObj_Tar_L', 'StuckInSludge', 'sludge'),
        ('Vine_End', 'ModelBind', 'vine'),
        ('WallCrack', 'BuriedInCrackObject', 'wall'),
    ],
)
def test_what_holds_the_chest_links_to_it(linker: str, link: str, hint: str):
    assert hint_of('TBox_Field_Iron', actor(linker, 2, (link, 1))) == hint


def test_a_chest_in_an_enemy_camp_opens_once_it_is_cleared():
    assert hint_of('TBox_Field_Enemy_Assassin') == 'camp'


@pytest.mark.parametrize(
    ('other', 'link', 'hint'),
    [('FldObj_EnemyLookoutBanana_A', 'StackInfo', 'lookout'), ('Animal_Dog_B', 'FellowDogLink1', 'dog')],
)
def test_the_chest_links_to_what_it_stands_on_or_the_dog_that_knows_it(other: str, link: str, hint: str):
    assert hint_of('TBox_Field_Wood', actor(other, 2), links=((link, 2),)) == hint


def test_other_links_say_nothing():
    quest = actor('EventRequestActor', 2, ('Reference', 1))
    rock = actor('Obj_RockBroken_A', 3)

    assert hint_of('TBox_Field_Stone', quest, rock, links=(('StackInfo', 3), ('StackInfo', 99))) is None
    assert hint_of('TBox_Field_Stone', actor('Npc_Road', 4, ('ModelBind', 1))) is None
