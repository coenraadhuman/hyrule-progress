"""The actors placed in a made-up Breath of the Wild map: shrine entrances and what seals them, Korok puzzles,
bosses, chests, services, dragons and memories. Small, and nothing from the game itself."""

from typing import Any


def actor(unit: str, h: int, at: list[float] | None, links: tuple[tuple[int, str], ...] = (), **params: Any) -> dict:
    """A placed actor: its name, HashId, place, links to other actors ((HashId, link name)) and !Parameters."""
    o: dict[str, Any] = {'UnitConfigName': unit, 'HashId': h}
    if at is not None:
        o['Translate'] = at
    if links:
        o['LinksToObj'] = [{'DestUnitHashId': d, 'DefinitionName': n} for d, n in links]
    if params:
        o['!Parameters'] = params
    return o


def shrine_at(n: int) -> list[float]:
    return [1000.0 + 500 * n, 0.0, 0.0]


def near(at: list[float], dx: float) -> list[float]:
    return [at[0] + dx, at[1], at[2]]


SHRINE_SEALS = [
    actor('DgnObj_DungeonEntrance_A_01', 201, near(shrine_at(1), 5)),
    actor('IceWall_A', 202, near(shrine_at(1), 8), links=((201, 'Basic'),)),
    actor('DgnObj_EntranceShutter_A_01', 211, near(shrine_at(2), 5)),
    actor('LinkTagAnd', 212, near(shrine_at(2), 9), links=((211, 'Create'),), SaveFlag='Flag_SealOpen'),
    actor('LinkTagOr', 213, near(shrine_at(2), 9), links=((211, 'Create'),)),
    actor('DgnObj_DungeonEntranceSP_A_01', 221, near(shrine_at(3), 5)),
    actor('LinkTagAnd', 222, near(shrine_at(3), 9), links=((221, 'Create'),), SaveFlag='Qst_Later_Done'),
    actor('DgnObj_WarpPointSP', 231, near(shrine_at(4), 5)),
    actor('LinkTagAnd', 232, near(shrine_at(4), 9), links=((231, 'Create'),), SaveFlag='Flag_Hidden'),
    actor('DgnObj_EntranceTerminal_A_01', 241, near(shrine_at(5), 5)),
    actor('LinkTagAnd', 242, near(shrine_at(5), 9), links=((241, 'Create'),), SaveFlag='Flag_Sealed'),
    actor('Npc_Guard', 243, near(shrine_at(5), 9), links=((241, 'Basic'),), SaveFlag='Flag_Ignored'),
]
KOROK_AT = [8000.0, 50.0, 0.0]
KOROKS = [
    actor('Npc_HiddenKorokGround', 100, KOROK_AT, IsHiddenKorokLiftAppear=True),
    actor('Npc_HiddenKorokFly', 101, near(KOROK_AT, 100)),
    actor('Obj_Plant_Korok_A_01', 111, near(KOROK_AT, 110), links=((112, 'Create'),)),
    actor('Obj_Plant_Korok_A_02', 112, near(KOROK_AT, 120), links=((115, 'Basic'),)),
    actor('LinkTagAnd', 115, near(KOROK_AT, 125), links=((113, 'Create'),)),
    actor('Obj_Plant_Korok_A_03', 113, near(KOROK_AT, 130), links=((101, 'Create'), (111, 'Create'), (113, 'Create'))),
]
BOSS_AT = [9000.0, 20.0, 0.0]
BOSSES = [
    actor('Enemy_Giant_Junior', 10, BOSS_AT, EquipItem1='Weapon_Sword_001', EquipItem2='Default',
          EquipItem3='Weapon_Unnamed'),
    actor('Enemy_Giant_Bone_AllDay', 11, near(BOSS_AT, 100)),
    actor('Enemy_Golem_Fire_R', 12, near(BOSS_AT, 200)),
    actor('Enemy_Sandworm', 13, near(BOSS_AT, 300)),
    actor('Enemy_Golem_Junior', 17, near(BOSS_AT, 600), EquipItem1='Weapon_Sword_001'),
    actor('Enemy_Lynel_Senior', 14, near(BOSS_AT, 400)),
    actor('Enemy_Lynel_Dark', 15, near(BOSS_AT, 500)),
]  # fmt: skip
CHEST_AT = [10000.0, 0.0, 0.0]
CHESTS = [
    actor('TBox_Field_Enemy_Normal', 30, CHEST_AT, DropActor='Item_Fruit_A'),
    actor('TBox_Field_Iron', 31, near(CHEST_AT, 100), DropActor='Armor_001_Upper'),
    actor('TBox_Field_Wood', 32, near(CHEST_AT, 200), DropActor='Item_Unnamed'),
    actor('TBox_Field_Stone', 33, near(CHEST_AT, 300)),
    actor('TBox_Field_Wood', 34, near(CHEST_AT, 400), DropActor='Item_Fruit_A'),
    actor('TBox_Field_Wood', 36, near(CHEST_AT, 500), DropActor='Obj_AncientArrow_A_01'),
]
SERVICES = [
    actor('TwnObj_GoddesStatue_A_02', 40, [3000.0, 0.0, 3000.0]),
    actor('TwnObj_GoddesStatue_B', 41, [3010.0, 0.0, 3000.0]),
    actor('Item_CookSet', 42, [3200.0, 0.0, 3000.0]),
    actor('Item_CookSet', 43, [3201.0, 0.0, 3000.0]),
    actor('Item_CookSet', 44, [3500.0, 0.0, 3000.0]),
    actor('Item_CookSetX', 45, [3700.0, 0.0, 3000.0]),
]
OTHERS = [
    actor('FldObj_RockZoraRelief_A_M_02_ma', 50, [6000.0, 0.0, 0.0]),
    actor('FldObj_RockZoraRelief_A_M_01_ma', 51, [6100.0, 0.0, 0.0]),
    actor('FldObj_RockZoraRelief_A_M_03_ma', 52, [6200.0, 0.0, 0.0]),
    actor('HorseGod', 53, [6300.0, 0.0, 0.0], TraversePos=[6310.0, 1.0, 0.0]),
    actor('HorseGod_Sub', 54, [6400.0, 0.0, 0.0]),
    actor('Npc_DressFairy_00', 55, [6500.0, 0.0, 0.0]),
    actor('Npc_DressFairy_03', 56, [6600.0, 0.0, 0.0]),
    actor('GreatFairyBeforeRevival', 57, [6700.0, 0.0, 0.0]),
]
MEMORIES = [
    actor('RememberTag', 60, [7000.0, 0.0, 0.0], TraversePos=[7001.0, 2.0, 0.0]) | {'UniqueName': 'Demo126_0'},
    actor('RememberTag', 61, [7100.0, 0.0, 0.0]) | {'UniqueName': 'Demo127_0'},
    actor('RememberTag', 62, [7200.0, 0.0, 0.0]) | {'UniqueName': 'Demo128_0'},
    actor('RememberTag', 63, [7300.0, 0.0, 0.0]) | {'UniqueName': 'Demo138_0'},
    actor('RememberTag', 64, [7400.0, 0.0, 0.0]) | {'UniqueName': 'Demo130_0'},
]
DRAGON_START, DRAGON_TURN, DRAGON_END = [5000.0, 200.0, 5000.0], [5100.0, 300.0, 5000.0], [5200.0, 250.0, 5100.0]
DRAGONS = [
    actor('Enemy_Dragon_Farosh', 70, [5000.0, -500.0, 5000.0]),
    actor('Enemy_Dragon_Naydra', 71, [5000.0, -500.0, 5100.0]),
    actor('Enemy_Dragon_Dinraal', 72, [5000.0, -500.0, 5200.0]),
    actor('FldObj_Rock', 73, [5010.0, 150.0, 5000.0]),
    actor('FldObj_Rock', 74, [5020.0, 400.0, 5000.0]),
]


def rail(h: int, name: str, *points: list[float]) -> dict:
    return {'HashId': h, 'UniqueName': name, 'RailPoints': [{'Translate': p} for p in points]}


RAILS = [
    rail(501, 'Dragon_Farosh_Route_B', DRAGON_TURN, DRAGON_END),
    rail(502, 'Dragon_Farosh_Route_A', DRAGON_START, DRAGON_TURN),
    rail(503, 'Dragon_Dinraal_Route_A', DRAGON_START),
    rail(501, 'Dragon_Farosh_Copy', DRAGON_START, DRAGON_END),
]
