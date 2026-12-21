"""Breath of the Wild's placed actors one at a time: the game's name for an actor or the one it varies, and what each
kind of actor on the map gives (Zora monuments, Malanya, Great Fairies, bosses, Lynels, chests). Made-up actors; the
whole build from made-up game files is in test_map_actors.py."""

from botw_romfs import crc
from botw_world import actor

from hyrule_progress.games.botw.mapactors import ActorNames, PlacedActors
from hyrule_progress.games.botw.mapsections import Links

HERE = [1.0, 2.0, 3.0]
AT = {'x': 1.0, 'y': 2.0, 'z': 3.0}
NAMES = ActorNames(
    {'Enemy_Giant_Name': 'Hinox', 'AncientArrow_Name': 'Ancient Arrow', 'Npc_DressFairy_Name': 'Great Fairy Kaysa'}
)


def placed(objs: list[dict], *flags: str, dlc: frozenset = frozenset()) -> dict:
    monuments = {'Talk_ZoraRelief_Mess_02': 'The Old Tale\nmore text'}
    return PlacedActors(NAMES, set(flags), Links(objs), monuments, dlc).entries(objs)


def test_an_actor_without_a_name_of_its_own_takes_the_one_it_varies():
    assert NAMES('Enemy_Giant_Bone_AllDay') == 'Hinox'
    assert NAMES('Obj_AncientArrow_A_01') == 'Ancient Arrow'
    assert NAMES('Obj_Nothing') is None


def test_monuments_in_order_with_the_first_line_of_their_text():
    objs = [actor(f'FldObj_RockZoraRelief_A_M_{n:02d}_ma', n, HERE) for n in (2, 1)]

    found = placed(objs, 'ZoraRelief_Check_02')['zora_monuments']

    assert found == [
        {
            'display_name': None,
            'number': 1,
            'position': AT,
            'actor': 'FldObj_RockZoraRelief_A_M_01_ma',
            'completion_hash': None,
        },
        {
            'display_name': 'The Old Tale',
            'number': 2,
            'position': AT,
            'actor': 'FldObj_RockZoraRelief_A_M_02_ma',
            'completion_hash': crc('ZoraRelief_Check_02'),
        },
    ]


def test_malanya_where_link_stands_and_a_great_fairy_by_her_fountain():
    objs = [actor('HorseGod', 1, HERE, TraversePos=[5.0, 6.0, 7.0]), actor('Npc_DressFairy_01', 2, HERE)]

    found = placed(objs, 'RevivalGreatFairy2')

    assert found['horse_gods'] == [{'display_name': 'HorseGod', 'actor': 'HorseGod', 'position': pos(5, 6, 7)}]
    assert found['great_fairies'] == [
        {
            'display_name': 'Great Fairy Kaysa',
            'position': AT,
            'completion_hash': crc('RevivalGreatFairy2'),
            'actor': 'Npc_DressFairy_01',
        }
    ]


def pos(x: float, y: float, z: float) -> dict:
    return {'x': x, 'y': y, 'z': z}


def test_a_boss_needs_its_flag_and_a_hinox_wears_its_weapons():
    objs = [
        actor('Enemy_Giant_Junior', 1, HERE, EquipItem1='Obj_AncientArrow_A_01', EquipItem2='Default'),
        actor('Enemy_Golem_Fire_R', 2, HERE),
        actor('Enemy_Sandworm', 3, HERE),
    ]

    found = placed(objs, 'MainField_IsDefeat_Enemy_Giant_Junior_1', 'MainField_IsDefeat_Enemy_Golem_Fire_R_2')

    assert [(o['actor'], o.get('necklace')) for o in found['hinoxes']] == [('Enemy_Giant_Junior', ['Ancient Arrow'])]
    assert found['taluses'] == found['moldugas'] == []  # (a quest's boss; no flag)


def test_lynels_and_actors_with_no_place():
    objs = [actor('Enemy_Lynel_Senior', 1, HERE), actor('Enemy_Lynel_Dark', 2, None)]

    assert placed(objs)['lynels'] == [{'display_name': 'Lynel', 'position': AT, 'actor': 'Enemy_Lynel_Senior'}]


def test_chests_by_what_is_inside_with_how_they_are_hidden():
    objs = [
        actor('TBox_Field_Iron', 1, HERE, DropActor='Armor_001_Head'),
        actor('TBox_Field_Enemy', 2, HERE, DropActor='Obj_AncientArrow_A_01'),
        actor('TBox_Field_Wood', 3, HERE),
    ]

    found = placed(objs, 'MainField_TBox_Field_Iron_1', 'MainField_TBox_Field_Enemy_2', dlc=frozenset({1}))

    assert found['armor_chests'] == [
        {
            'completion_hash': crc('MainField_TBox_Field_Iron_1'),
            'position': AT,
            'actor': 'TBox_Field_Iron',
            'dlc': True,
            'display_name': 'Armor_001_Head',
            'drop': 'Armor_001_Head',
        }
    ]
    assert [(o['hint'], o['display_name']) for o in found['treasure_chests']] == [('camp', 'Ancient Arrow')]
