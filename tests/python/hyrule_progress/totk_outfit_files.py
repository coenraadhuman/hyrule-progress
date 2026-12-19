"""Made-up game files the TotK outfits build reads: the armor table, actor packs (armor and shop
parameters), location areas, icons and text; and what the map data build would have found."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from game_files import byml, sarc
from texture_files import Texture, bntx
from totk_romfs import game_romfs, messages

RGBA = 0x0B


def actor(name: str) -> str:
    return f'Work/Actor/{name}.engine__actor__ActorParam.gyml'


def armor(name: str, **fields: Any) -> dict[str, Any]:
    return {'__RowId': name, 'PouchCategory': 'Armor', **fields}


POUCH = [
    armor('Armor_001_Head', ArmorNextRankActor=actor('Armor_002_Head'), BuyingPrice=50, ArmorEffectType='ResistCold'),
    armor('Armor_002_Head', ArmorEffectType='ResistCold'),  # the first upgrade
    armor('Armor_003_Upper', ArmorEffectType='SwimFaster', BuyingPrice=0),
    armor('Armor_005_Head_B'),  # hood down
    armor('Armor_006_Lower'),  # no name: unused
    armor('Armor_007_Lower'),  # a second copy of a name
    armor('Armor_024_Head', ArmorEffectType='None'),
    {'__RowId': 'Item_Plant_O', 'PouchCategory': 'Material'},
]
TEXT = {
    'ActorMsg/PouchContent': {
        'Armor_001_Head_Name': 'Hylian Hood',
        'Armor_002_Head_Name': 'Hylian Hood',
        'Armor_003_Upper_Name': 'Tunic',
        'Armor_005_Head_B_Name': 'Hylian Hood (down)',
        'Armor_007_Lower_Name': 'Hylian Hood',
        'Armor_024_Head_Name': 'Diadem',
        'Item_PlantGet_O_Name': 'Hyrule Herb',  # named as the picked-up actor
    },
    'ActorMsg/Npc': {'Npc_Armor_Name': 'Shopkeeper', 'Npc_Wanderer_Name': 'Wanderer'},
    'StaticMsg/Buff': {'ResistCold': 'Cold Resistance', 'SwordBeamUp': 'Sword Beam Up'},  # SwimFaster has none
    'LocationMsg/Location': {'Hateno': 'Hateno Village'},
}


def pack(files: Mapping[str, object]) -> bytes:
    return sarc({name: byml(data) for name, data in files.items()})


def goods(item: str, **fields: Any) -> dict[str, Any]:
    return {'Actor': actor(item), **fields}


def shop(*items: dict[str, Any]) -> bytes:
    return pack({'Component/ShopParam/Shop.game__component__ShopParam.bgyml': {'GoodsList': list(items)}})


UPGRADE = {'Items': [{'Actor': actor('Item_Plant_O'), 'Number': 3}, {'Actor': actor('Item_Ore_A')}], 'Price': 10}
HOOD_PACK = {
    'Component/ArmorParam/Armor_001_Head.game__component__ArmorParam.bgyml': {'SeriesName': 'Hylia'},
    'GameParameter/GameParameterTable/Armor_001_Head.bgyml': {'Components': {'EnhancementMaterial': '?Work/Up.bgyml'}},
    'Work/Up.bgyml': UPGRADE,
}
PLACED = {'Npc_Armor_Hateno001': [[0.04, 0, 0]], 'TwnObj_DemonStatue_A': [[1000, 0, 0], [1001, 0, 0]],
          'TwnObj_DemonStatue_B': [[2000, 0, 0]]}  # fmt: skip
MAP_DATA = {
    'locations': [{'display_name': 'Lookout Landing', 'position': {'x': 1000, 'y': 0, 'z': 50}}],
    'shrines': [{'display_name': '', 'position': {'x': 0, 'y': 0, 'z': 0}}],
    'armor_chests': [
        {'drop': 'Armor_024_Head', 'position': {'x': 900.04, 'y': 0, 'z': 0}},
        {'position': {'x': 0, 'y': 0, 'z': 0}},  # what it holds isn't known
    ],
}

SET_BONUSES = {'SeriesArmorEffectList': [{'ArmorEffect': [{'ArmorEffectType': 'AttackUp'}], 'SeriesName': 'Hylia'}]}
ONCE_FOUND = goods('Armor_003_Upper', ReleaseRequirements={'IsCheckGetFlag': True})


def outfit_romfs(folder: Path) -> Path:
    town = {'LocationName': 'Work/Location/Hateno.gyml', 'Trans': [[10, 0, 10]]}
    files = {
        'RSDB/PouchActorInfo.Product.110.rstbl.byml.zs': byml(POUCH),
        'Mals/USen.Product.110.sarc.zs': messages(TEXT),
        'Banc/MainField/LocationArea/MainField.locationarea.byml.zs': byml(
            {'City': [town], 'Stable': [{'LocationName': 'Unnamed', 'Trans': [[5, 0, 5]]}], 'Shrine': [town]}
        ),
        'Banc/MinusField/LocationArea/MinusField.locationarea.byml.zs': byml({}),
        'GameParameter/SeriesArmorEffectParamList/Default.game__equipment__SeriesArmorEffectParamList.bgyml': byml(
            SET_BONUSES
        ),
        'Pack/Actor/Armor_001_Head.pack.zs': pack(HOOD_PACK),
        'Pack/Actor/Armor_003_Upper.pack.zs': pack({}),
        'Pack/Actor/Npc_Armor_Hateno001.pack.zs': shop(
            goods('Armor_001_Head', PriceOffset=5),
            goods('Armor_001_Head', PriceOffset=5),  # listed twice: one source
            ONCE_FOUND,
            goods(
                'Armor_024_Head',
                Currency='MinusRupee',
                ReleaseRequirements={'IsCheckReleaseGameData': True, 'ReleaseGameData': 'Flag'},
            ),
            goods('Item_Apple'),
        ),
        'Pack/Actor/Npc_Unnamed.pack.zs': shop(goods('Armor_001_Head')),
        'Pack/Actor/Npc_Food.pack.zs': shop(goods('Item_Apple')),
        'Pack/Actor/Npc_Talker.pack.zs': pack({}),
        'Pack/Actor/Npc_Broken.pack.zs': b'not an archive',
        'Pack/Actor/TwnObj_DemonStatue_A.pack.zs': shop(ONCE_FOUND),
        'Pack/Actor/TwnObj_DemonStatue_B.pack.zs': shop(ONCE_FOUND),
        'Pack/Actor/Enemy_Moblin.pack.zs': shop(goods('Armor_001_Head')),  # not a shop
        'UI/Tex/Icon/Armor_001_Head.bntx.zs': bntx([Texture('Icon', RGBA, 1, 1, b'\1\2\3\4')]),
        'UI/Tex/Icon/Armor_003_Upper.bntx.zs': b'not a texture',
    }
    return game_romfs(folder, files)
