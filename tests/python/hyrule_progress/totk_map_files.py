"""Made-up game files the TotK map data build reads: the location index, device dispensers, Korok
seeds and friends, placed actors (bosses, chests, signposts, puzzle pieces, landmarks), game data and text."""

from pathlib import Path
from typing import Any

from game_files import byml
from totk_dragon_files import DRAGON_FILES
from totk_romfs import game_romfs, messages, u32
from totk_schema_files import SCHEMA_FILES


def area(name: str, *spots: list[float], **fields: Any) -> dict[str, Any]:
    return {'LocationName': f'Work/Location/{name}.game__location__LocationName.gyml', 'Trans': list(spots), **fields}


def placed(gyaml: str, h: int, at: list[float] | None, **dynamic: Any) -> dict[str, Any]:
    a: dict[str, Any] = {'Gyaml': gyaml, 'Hash': h}
    if at is not None:
        a['Translate'] = at
    if dynamic:
        a['Dynamic'] = dynamic
    return a


MAIN_AREA = {
    'Shrine': [area('Dungeon001', [100, 0, 0])],
    'CheckPoint': [area('Lightroot001', [100, 0, 0])],
    'CaveEntranceNormal': [
        area('Cave001', [200, 0, 0], [210, 0, 0], CaveMarkerInfo=[{'Trans': [205, 0, 0]}]),
        area('Cave001', [220, 0, 0], CaveMarkerInfo=[{'Trans': [225, 0, 0]}]),  # its Bubbul once
        area('DeepHole001', [230, 0, 0]),
    ],
    'CaveEntranceSpecial': [area('Chasm001', [300, 0, 0])],
    'CaveEntranceWell': [area('Well001', [400, 0, 0])],
    'Tower': [area('Tower01', [500, 0, 0])],
    'DragonTears': [area('DragonTears01', [600, 0, 0]), area('DragonTears02', [650, 0, 0]),
                    area('DragonTearsX', [680, 0, 0])],
    'City': [area('Hateno', [700, 0, 0])],
    'SpotBigMountain': [area('Peak', [710, 0, 0])],
    'SpotBigStatue': [area('DemonStatue_02', [715, 0, 0])],
    'Shop': [area('SmeltShopGolem_10', [720, 0, 0]), area('NoSpot')],
    'Stable': [area('FaronHatago000', [7500, 0, 0], [7510, 0, 0])],
    'SpotBigOther': [area('HatenoLabo', [7600, 0, 0])],
    'SpotSmallArtifact': [area('AncientLabo', [7700, 0, 0]), area('SmallSpot', [7800, 0, 0])],
}  # fmt: skip
NAMES = {
    'Dungeon001': 'Ukouh Shrine',
    'Lightroot001': 'Ukouh Lightroot',
    'Cave001': 'Cave One',
    'Hateno': 'Hateno Village',
    'DragonTears02': 'The Second Tear',
    'Zora_Waterworks': 'Waterworks',
    'DemonStatue_01': 'Bargainer Statue',
    'FaronHatago000': 'Dueling Peaks Stable',
    'HatenoLabo': 'Hateno Ancient Tech Lab',
}
BOOL_FLAGS = [
    'IsDefeatBossEnemy.40',
    'IsDefeatBossEnemy.46',
    'IsGetCaveMasterMedal.Zora_Waterworks',
    'IsVisitLocation.DemonStatue_01',
    'IsVisitLocation.DemonStatue_02',
    'IsGetCaveMasterMedal.Cave001',
    'Complete_DragonTears01',
    'Complete_DragonTears02',
    'IsAppear_DressFairy_01',
]
ACTORS = [
    # Koroks: the puzzle by the Korok actor's HideType, and the puzzle's pieces nearby
    placed('Npc_HiddenKorokFly', 11, [1000, 0, 0], HideType=3),
    placed('Obj_Plant_Korok_A_01', 90, [900, 0, 0], TrackingFlowerType=1),
    placed('Obj_Plant_Korok_A_01', 91, [950, 0, 0]),
    placed('Obj_Plant_Korok_A_01', 92, [990, 0, 0], TrackingFlowerType=2),
    placed('Npc_HiddenKorokGround', 12, [1100, 0, 0], HideType=10),
    placed('Obj_KorokPotFixedVine_A_01', 93, [1110, 0, 0]),
    placed('Npc_HiddenKorokGround', 13, [1200, 0, 0], HideType=4),
    placed('FldObj_KorokStartingBlock_A_01', 94, [1250, 0, 0]),
    placed('Npc_HiddenKorokGround', 14, [1300, 0, 0], HideType=11),
    placed('FldObj_KorokGoalBlock_A_02', 95, [1320, 0, 0]),
    placed('Npc_HiddenKorokGround', 15, [1400, 0, 0]),
    placed('Npc_HiddenKorokGround', 16, [1500, 0, 0], HideType=99),
    placed('Npc_HiddenKorokGround', 17, [1600, 0, 0], HideType=10),  # no pot nearby
    # Korok friends: the one who waits links to where its partner is
    placed('KorokCarryPassenger_Pair', 21, [1700, 0, 0]) | {'Links': [{'Dst': 99}, {'Dst': 22}]},
    placed('KorokCarry_Destination', 22, [1800, 0, 0]),
    placed('KorokCarryPassenger_Pair', 23, [1900, 0, 0]),  # no partner
    # bosses, Lynels and other enemies
    # (a Hinox's necklace: the weapons it drops; its health bar's title: Nickname)
    placed(
        'Enemy_Giant_Junior',
        40,
        [2000, 0, 0],
        DAC_ElementActorName_0='Weapon_Sword_112',
        DAC_ElementActorName_1='Weapon_Bow_002',
        DAC_ElementActorName_2='Weapon_Unnamed',
        Life_BossLifeGaugeSubtitle='Ground_091',
    ),
    placed(
        'Enemy_Giant_Junior_KeyCrystal',
        46,
        [2600, 0, 0],
        DAC_ElementActorName_0='FldObj_KeyCrystal',
        Life_BossLifeGaugeSubtitle='Ground_999',
    ),
    placed('Enemy_Golem_Junior', 41, [2100, 0, 0]),  # no defeat flag: not tracked
    placed('Enemy_Bokoblin_Junior', 42, [2200, 0, 0]),
    placed('Enemy_Lynel_Senior', 43, [2300, 0, 0]),
    placed('Enemy_Lynel_Dark_Boss', 44, [2400, 0, 0]),
    placed('Enemy_Giant_Junior', 40, [2500, 0, 0]),  # placed twice: once on the map
    placed('Enemy_Giant_Junior', 45, None),  # nowhere
    # chests, by what they hold
    placed('TBox_Field_Iron', 60, [3000, 0, 0], Drop__DropActor='Obj_SageWill'),
    placed('TBox_Field_Iron', 61, [3100, 0, 0], Drop__DropActor='Obj_TreasureMap_07'),
    placed('TBox_Field_Iron', 62, [3200, 0, 0], Drop__DropActor='Obj_AutoBuilderDraftAssassin_01'),
    placed('TBox_Field_Iron', 63, [3300, 0, 0], Drop__DropActor='Armor_001_Head'),
    placed('TBox_Field_Iron', 64, [3400, 0, 0], Drop__DropActor='Item_Ore_A_05'),
    placed('TBox_Field_Iron', 65, [3500, 0, 0]),
    placed('TBox_Field_Iron', 66, [3600, 0, 0], Drop__DropActor='Armor_999_Head'),
    placed('IceWall', 130, [3400, 0, 0]) | {'Links': [{'Name': 'FrozenInIce', 'Dst': 64}]},  # the Diamond is frozen
    placed('Npc_CraftSignboard001', 50, [4000, 0, 0]),
    # Bubbul frogs: where their cave has no map marker, at the frog
    placed('Enemy_CaveMaster', 70, [5000, 0, 0], LocationName='Zora_Waterworks'),
    placed('Enemy_CaveMaster', 71, [5100, 0, 0], LocationName='Cave001'),
    placed('Enemy_CaveMaster', 72, [5200, 0, 0]),
    placed('Enemy_CaveMaster', 73, [5300, 0, 0], LocationName='NoMedal'),
    # map markers of places without a location area
    placed('LocationMarker', 74, [6000, 0, 0], Location='DemonStatue_01'),
    placed('LocationMarker', 75, [6100, 0, 0], Location='Hateno'),
    placed('LocationMarker', 77, [6300, 0, 0], Location='DemonStatue_02'),  # in the index already
    placed('LocationMarker', 76, [6200, 0, 0], Location='SmeltShopGolem_02'),
    placed('FldObj_DragonTears_01', 80, [610, 0, 0]),
    placed('FldObj_DragonTears_01', 84, [660, 0, 0]),
    placed('Npc_DressFairy_01', 81, [7000, 0, 0]),
    placed('Npc_DressFairy_02', 82, [7100, 0, 0]),  # no flag
    placed('Npc_Armor_Hateno001', 83, [700, 0, 0]),  # a shopkeeper
    # Malanya, and the signs at the stables that tell of her
    placed('HorseGod001', 100, [8000, 0, 0], AppearGmaeData='IsAppear_HorseGod'),
    placed('HorseGodTextNPC', 101, [8100, 0, 0]),
    # places to use: Goddess Statues and cooking pots, lit or not
    placed('TwnObj_GoddesStatue_A_02', 110, [7520, 0, 0]),
    placed('TwnObj_GoddesStatue_Courage_A_10', 111, [7530, 0, 0]),  # (the same statue)
    placed('Item_CookSet', 112, [8500, 0, 0]),
    placed('Item_CookSetOnFire', 113, [8501, 0, 0]),  # (the same pot)
    placed('Item_CookSetOnFire_C', 114, [8600, 0, 0]),
    placed('Item_CookSet_PanOnly', 115, [8700, 0, 0]),
]


def map_romfs(folder: Path) -> Path:
    text = {
        'LocationMsg/Location': NAMES,
        'ActorMsg/AutoBuilderDraft': {
            'Obj_AutoBuilderDraft_00_Name': 'Schema Stone: Hover',
            'Obj_AutoBuilderDraft_01_Name': 'Schema Stone: Balloon',
            'Obj_AutoBuilderDraft_03_Name': 'Schema Stone: Cart',
        },
        'ActorMsg/PouchContent': {
            'Armor_001_Head_Name': 'Hylian Hood',
            'Item_Ore_A_Name': 'Diamond',
            'Weapon_Sword_112_Name': 'Rusty Sword',
            'Weapon_Bow_002_Name': 'Wooden Bow',
            'Item_Enemy_39_Name': "Fire Dragon's Claw",
            'Item_Enemy_211_Name': "Fire Dragon's Horn",
        },
        'ActorMsg/Nickname': {'Ground_091': 'North Spring'},
        'ActorMsg/Npc': {'Npc_DressFairy_01_Name': 'Great Fairy Kaysa', 'HorseGod001_Name': 'Malanya'},
        'ActorMsg/PictureBook': {
            'Enemy_Lynel_Senior_Name': 'White-Maned Lynel',
            'Enemy_Giant_Junior_Name': 'Hinox',
            'Enemy_Dragon_Fire_Name': 'Fire Dragon',
        },
    }
    files = {
        'Mals/USen.Product.110.sarc.zs': messages(text),
        'Banc/MainField/LocationArea/MainField.locationarea.byml.zs': byml(MAIN_AREA),
        'Banc/MinusField/LocationArea/MinusField.locationarea.byml.zs': byml({'Shrine': None}),
        'Banc/MainField/RecycleBox/MainField.recyclebox.byml.zs': byml({'123': {'Trans': [800, 0, 0]}}),
        'Banc/MinusField/RecycleBox/MinusField.recyclebox.byml.zs': byml({}),
        'Banc/MainField/HiddenKorok/MainField.hiddenkorok.byml.zs': byml({
            'HiddenKorok': {str(h): [x + 5, 0, 0] for h, x in ((11, 1000), (12, 1100), (13, 1200), (14, 1300),
                                                                 (15, 1400), (16, 1500), (17, 1600), (18, 1650))},
            'CarryKorok': {'21': [1801, 0, 0], '23': [1950, 0, 0]},
        }),
        'GameData/GameDataList.Product.110.byml.zs': byml({'Data': {'Bool': [{'Hash': u32(f)} for f in BOOL_FLAGS]}}),
        'RSDB/PouchActorInfo.Product.110.rstbl.byml.zs': byml(
            [{'__RowId': 'Obj_TreasureMap_07', 'TreasureMapContent': 'Work/Actor/Armor_001_Head.gyml'},
             {'__RowId': 'Item_Apple'}]
        ),
        'Banc/MainField/A-1_Static.bcett.byml.zs': byml({'Actors': ACTORS}),
        'Banc/MinusField/Cave/Cave001.bcett.byml.zs': byml({'Actors': None}),
        **DRAGON_FILES,
        **SCHEMA_FILES,
        'Banc/MainField/Unused/A-1.bcett.byml.zs': byml({'Actors': [placed('Enemy_Giant_Junior', 49, [0, 0, 0])]}),
    }  # fmt: skip
    return game_romfs(folder, files)
