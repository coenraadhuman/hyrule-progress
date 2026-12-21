"""The made-up Breath of the Wild game files the map, quest and outfit builds read: the text, the save flags,
Static.smubin's markers and Koroks, the map's names, the quest list and the placed actors (botw_world), laid out
in an extracted folder as Savage Wind keeps it."""

from pathlib import Path

import botw_world as world
from botw_outfit_files import NAMES, OUTFIT_ACTORS, OUTFIT_FILES, OUTFIT_FLAGS
from botw_quest_files import QUEST_FLAGS, QUEST_TEXTS, QUESTS, SETTERS
from botw_romfs import ParamList, aamp, drop_table, extracted, game_data, message_pack
from game_files import byml, sarc

TEXTS = {
    'StaticMsg/LocationMarker': {
        'Kakariko': 'Kakariko Village', 'Hateno_Labo': 'Hateno Tech Lab', 'Hatago01': 'Dueling Peaks Stable',
        'Bridge': 'Small Bridge', 'Lookout': 'Lookout Point', 'Tower01': 'Tower One', 'RemainsWind': 'Vah Medoh',
        'Lake': 'Lake Hylia', 'Field': 'Hyrule Field', 'Dungeon000': 'Oman Au Shrine (marker)',
    },
    'StaticMsg/Dungeon': {
        'Dungeon000': 'Oman Au Shrine', 'Dungeon000_sub': 'Magnesis Trial', 'Dungeon001': 'Ice Shrine',
        'Dungeon002': 'Quest Shrine', 'Dungeon003': 'Later Shrine', 'Dungeon004': 'Hidden Shrine',
        'Dungeon005': 'Sealed Shrine', 'Dungeon120': 'Ballad Shrine',
    },
    'ActorType/Enemy': {
        'Enemy_Giant_Junior_Name': 'Hinox', 'Enemy_Giant_Bone_Name': 'Stalnox',
        'Enemy_Golem_Junior_Name': 'Stone Talus', 'Enemy_Lynel_Senior_Name': 'Lynel',
        'Enemy_Dragon_Farosh_Name': 'Farosh', 'Item_Enemy_51_Name': "Farosh's Horn",
    },
    'ActorType/Item': {
        'Weapon_Sword_001_Name': "Traveler's Sword", 'Item_Fruit_A_Name': 'Apple',
        'AncientArrow_Name': 'Ancient Arrow',
        'Armor_001_Upper_Name': 'Hylian Tunic', 'Npc_DressFairy_Name': 'Great Fairy Cotera', 'HorseGod_Name': 'Malanya',
    },
    'EventFlowMsg/FldObj_RockZoraRelief_A_M_01_ma': {'Talk_ZoraRelief_Mess_01': ' The First Monument \nIts story'},
    'LayoutMsg/PauseMenu_00': {'0043': 'Lanayru Road', '0057': 'Hyrule Castle'},
    'LayoutMsg/AppAlbum_00': {'0000': 'West Gate'},
    **QUEST_TEXTS,
    'ActorType/Armor': NAMES,
    'StaticMsg/SpecialStatus': {
        'Cb_MasterSwordPowUp_Name': 'Master Sword Beam Up',
        'ResistCold_Name': 'Cold Resistance',
    },
}  # fmt: skip
FLAGS = [
    *(f'Clear_Dungeon{n:03d}' for n in (0, 1, 2, 3, 4, 5, 120)),
    *(f'Location_Dungeon{n:03d}' for n in (0, 120)),
    'MapTower_01', 'Clear_RemainsWind', 'Location_Kakariko', 'Location_Labo01', 'Location_Hatago01',
    'Location_Bridge', 'Location_Lookout', 'Location_Hyrule', 'Korok_100', 'Korok_101', 'Korok_102', 'Korok_X',
    'ZoraRelief_Check_01', 'ZoraRelief_Check_02', 'RevivalGreatFairy1', 'MainField_IsDefeat_Enemy_Giant_Junior_10',
    'MainField_IsDefeat_Enemy_Giant_Bone_AllDay_11', 'MainField_IsDefeat_Enemy_Golem_Fire_R_12',
    'MainField_IsDefeat_Enemy_Golem_Junior_17',
    'MainField_TBox_Field_Enemy_Normal_30', 'MainField_TBox_Field_Iron_31', 'MainField_TBox_Field_Wood_32',
    'MainField_TBox_Field_Stone_33', 'MainField_TBox_Field_Wood_36', 'IsPlayed_Demo126_0', 'IsPlayed_Demo128_0',
    'IsPlayed_Demo138_0', 'IsPlayed_Demo130_0', *QUEST_FLAGS, *OUTFIT_FLAGS,
]  # fmt: skip


def xyz(at: list[float]) -> dict[str, float]:
    return {'X': at[0], 'Y': at[1], 'Z': at[2]}


def marker(mid: str | None, icon: str | None, at: list[float], flag: str | None = None, **more: object) -> dict:
    m = {'MessageID': mid, 'Icon': icon, 'SaveFlag': flag or f'Location_{mid}', 'Translate': xyz(at), **more}
    return {k: v for k, v in m.items() if v is not None}


SHRINES = [marker(f'Dungeon{n:03d}', 'Dungeon', world.shrine_at(n)) for n in (0, 1, 2, 3, 4, 5, 6, 120)]
STATIC = {
    'LocationMarker': [
        *SHRINES,
        marker('Dungeon000', 'Dungeon', [0.0, 0.0, 0.0]),  # (a second marker of the same flag)
        marker(None, 'Dungeon', [0.0, 0.0, 0.0], 'Location_Nameless'),
        marker('Tower01', 'Tower', [2000.0, 0.0, 2000.0]),
        marker('TowerX', 'Tower', [2100.0, 0.0, 2000.0]),
        marker('Field', 'RemainsWind', [2200.0, 0.0, 2000.0], 'Location_RemainsWind1'),
        marker('Field', 'RemainsWind', [2300.0, 0.0, 2000.0], 'Location_RemainsWind2'),
        marker('Kakariko', 'Village', [3100.0, 0.0, 3000.0]),
        marker('Hateno_Labo', 'Labo', [3600.0, 0.0, 3600.0], 'Location_Labo01'),
        marker('Hatago01', 'Hatago', [3700.0, 0.0, 3700.0]),
        marker('Hyrule', None, [3800.0, 0.0, 3800.0]),
        marker('Nowhere', 'Village', [3900.0, 0.0, 3900.0]),
    ],
    'LocationPointer': [
        marker('Bridge', None, [4000.0, 0.0, 4000.0], ShowLevel=8),
        marker('Lookout', None, [4100.0, 0.0, 4100.0], PointerType=1),
    ],
    'KorokLocation': [
        {'Flag': f, 'Translate': xyz(world.near(world.KOROK_AT, dx))}
        for f, dx in (('Korok_100', 0), ('Korok_101', 100), ('Korok_102', 200), ('Korok_X', 300), ('Korok_999', 400))
    ]
    + [{'Translate': xyz(world.KOROK_AT)}],
}
REGION_NAMES = [
    {'MessageID': 'Lake', 'Translate': xyz([0.0, 0.0, 9000.0]), 'ShowLevel': 2, 'Type': 0},
    {'MessageID': 'Lake', 'Translate': xyz([300.0, 0.0, 9000.0]), 'ShowLevel': 2, 'Type': 0},
    {'MessageID': 'Lake', 'Translate': xyz([800.0, 0.0, 9000.0]), 'ShowLevel': 2, 'Type': 0},
    {'MessageID': 'Unknown', 'Translate': xyz([0.0, 0.0, 9100.0])},
    {'MessageID': 'Field'},
    {'MessageID': 'Field', 'Translate': xyz([0.0, 0.0, 9200.0])},
]
DRAGON_PACK = sarc(
    {
        'Actor/AIProgram/Enemy_Dragon_Farosh.baiprog': aamp(
            ParamList(
                {'AI_0': {'Name': 'Horn', 'Mode': 'Fly', 'Speed': 2}}, [ParamList({'Action_0': {'Table': 'Scale'}})]
            )
        ),
        'Actor/DropTable/Enemy_Dragon.bdrop': drop_table(
            {'Horn': ['Item_Enemy_51', 'Item_Enemy_52'], 'Scale': ['Item_Enemy_51'], 'Other': ['Item_Enemy_99']}
        ),
    }
)
SECTION_A1 = world.SHRINE_SEALS + world.KOROKS + world.BOSSES + world.CHESTS
SECTION_B2 = world.SERVICES + world.OTHERS + world.MEMORIES


def section(objs: list[dict], rails: list[dict] | None = None) -> bytes:
    return byml({'Objs': objs, 'Rails': rails or []})


def titlebg(a1: list[dict] = SECTION_A1) -> bytes:
    """The base game's pack of map sections (and quests), with these actors in section A-1."""
    return sarc(
        {
            'Map/MainField/A-1/A-1_Static.smubin': section(a1),
            'Map/MainField/A-1/A-1_Dynamic.smubin': section([world.actor('Enemy_Lynel_Overridden', 16, [0, 0, 0])]),
            'Map/MainField/D-4/D-4_Static.smubin': section(SETTERS),
            'Map/MainField/E-5/E-5_Static.smubin': section(OUTFIT_ACTORS),
            'Quest/QuestProduct.sbquestpack': byml(QUESTS),
        }
    )


def sections() -> dict[str, bytes]:
    """The map sections, each from another of the places the game keeps them."""
    return {
        'romfs/Pack/TitleBG.pack': titlebg(),
        'aoc1/Map/MainField/A-1/A-1_Dynamic.smubin': section([]),
        'aoc1/Pack/AocMainField.pack': sarc({'Map/MainField/B-2/B-2_Static.smubin': section(SECTION_B2)}),
        'romfs/Map/MainField/C-3/C-3_Dynamic.smubin': section(world.DRAGONS, world.RAILS),
    }


def bootup(static: dict = STATIC) -> bytes:
    return sarc(
        {
            'GameData/gamedata.ssarc': game_data(FLAGS, ['Number_Flag']),
            'Map/MainField/Static.smubin': byml(static),
            'Map/MainField/Location.smubin': byml(REGION_NAMES),
        }
    )


def map_files(folder: Path, more: dict[str, bytes] | None = None) -> Path:
    """The extracted folder of the map's world, with `more` files on top (b'' leaves a file out)."""
    files = {
        'romfs/Pack/Bootup.pack': bootup(),
        'romfs/Pack/Bootup_USen.pack': message_pack(TEXTS),
        'romfs/Actor/Pack/Enemy_Dragon_Farosh.sbactorpack': DRAGON_PACK,
        'romfs/UI/Album/pict_000.jpg': b'first photo',
        'romfs/UI/Album/pict_002.jpg': b'third photo',
        'romfs/UI/Album/pict_012.jpg': b'never shown',
        **sections(),
        **OUTFIT_FILES,
        **(more or {}),
    }
    return extracted(folder, {rel: data for rel, data in files.items() if data})
