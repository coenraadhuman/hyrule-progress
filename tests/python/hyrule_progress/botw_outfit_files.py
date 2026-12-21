"""The made-up armor of the Breath of the Wild game files: the actor list (ActorInfo.product.sbyml) with upgrade
levels, the shops' lists in the NPC actor packs, the mannequins, chests and shrine chests that hold a piece, the event
flows of the quests and people that hand pieces out, and the inventory icons."""

from pathlib import Path

from botw_events import event_pack, flow
from botw_romfs import ParamList, aamp, drop_table
from botw_world import actor
from game_files import byml, sarc
from texture_files import Texture, bntx

RGBA = 0x0B


def armor(name: str, slot: str, sort: int, **info: object) -> dict:
    return {'name': name, 'profile': slot, 'sortKey': sort, **info}


ACTORS = [
    armor(
        'Armor_001_Upper',
        'ArmorUpper',
        10,
        armorNextRankName='Armor_002_Upper',
        seriesArmorSeriesType='Hylia',
        armorEffectEffectType='None',
        seriesArmorEnableCompBonus=True,
        itemBuyingPrice=70,
    ),
    armor(
        'Armor_002_Upper',
        'ArmorUpper',
        11,
        armorNextRankName='Armor_003_Upper',
        normal0ItemName01='Item_Ore_A',
        normal0ItemNum01=3,
        normal0ItemName02='Armor_001_Upper',
        normal0ItemName03='Item_Mystery',
    ),
    armor('Armor_001_Head', 'ArmorHead', 12, seriesArmorSeriesType='Hylia', itemBuyingPrice=-1),
    armor('Armor_001_Head_B', 'ArmorHead', 13),
    armor('Armor_116_Upper', 'ArmorUpper', 20, seriesArmorSeriesType='Hero', armorEffectEffectType='BeamPowerUp'),
    armor('Armor_005_Head', 'ArmorHead', 30, seriesArmorSeriesType='Ancient'),
    armor('Armor_181_Head', 'ArmorHead', 40, seriesArmorSeriesType='Stalfos'),
    armor(
        'Armor_200_Head',
        'ArmorHead',
        50,
        seriesArmorSeriesType='AmiiboWindWaker',
        armorEffectEffectType='ResistColdAndWarmth',
        itemUseIconActorName='Armor_200_Icon',
    ),
    armor('Armor_170_Head', 'ArmorHead', 60, seriesArmorSeriesType='Phantom'),
    armor('Armor_175_Lower', 'ArmorLower', 61, seriesArmorSeriesType='Phantom'),
    armor('Armor_999_Head', 'ArmorHead', 70),
    armor('Armor_998_Head', 'ArmorHead', 71),
    {'name': 'Item_Fruit_A', 'profile': 'Item'},
    # what the amiibo rune drops: each figure's table (which figure is in no game file)
    {'name': 'Item_Amiibo_DropTable_002', 'profile': 'Item'},
    {'name': 'Item_Amiibo_DropTable_012', 'profile': 'Item'},
    {'name': 'Item_Amiibo_DropTable_024', 'profile': 'Item'},  # no actor pack
]
NAMES = {
    'Armor_001_Upper_Name': 'Hylian Tunic',
    'Armor_002_Upper_Name': 'Hylian Tunic',
    'Armor_001_Head_Name': 'Hylian Hood',
    'Armor_001_Head_B_Name': 'Hylian Hood',
    'Armor_116_Upper_Name': "Champion's Tunic",
    'Armor_005_Head_Name': 'Ancient Helm',
    'Armor_181_Head_Name': 'Divine Helm',
    'Armor_200_Head_Name': 'Cap of the Wind',
    'Armor_170_Head_Name': 'Phantom Helmet',
    'Armor_175_Lower_Name': 'Phantom Greaves',
    'Armor_999_Head_Name': 'Unused Helm',
    'Npc_Shop_A_Name': 'Shopkeeper',
    'Npc_oasis050_Name': 'Rhondson',
    'Npc_Dlc_Name': 'Traveller',
    'Item_Ore_A_Name': 'Amber\ue000',
}
GOT = [
    'Armor_001_Upper',
    'Armor_002_Upper',
    'Armor_001_Head',
    'Armor_001_Head_B',
    'Armor_116_Upper',
    'Armor_005_Head',
    'Armor_181_Head',
    'Armor_200_Head',
    'Armor_170_Head',
    'Armor_175_Lower',
    'Armor_998_Head',
]
OUTFIT_FLAGS = [f'IsGet_{a}' for a in GOT]
SHOP_AT = [3150.0, 400.0, 3000.0]  # (high above the town, as up a Rito tower)
OUTFIT_ACTORS = [
    actor('Npc_Shop_A', 120, SHOP_AT),
    actor('Npc_oasis050_2', 125, [3800.0, 0.0, 3900.0]),
    actor('NPC_Dlc', 126, [3900.0, 0.0, 3900.0]),
    actor('Mannequin_A', 121, [3160.0, 0.0, 3000.0], links=((120, 'ForSale'),), EquipArmorName1='Armor_001_Upper'),
    actor('Mannequin_A', 122, [3170.0, 0.0, 3000.0], links=((120, 'ForSale'),), EquipArmorName1='Armor_116_Upper'),
    actor('Mannequin_A', 123, [3180.0, 0.0, 3000.0], links=((120, 'Basic'),), EquipArmorName1='Armor_005_Head'),
    actor('Mannequin_A', 127, [3810.0, 0.0, 3900.0], links=((125, 'ForSale'),), EquipArmorName1='Armor_200_Head'),
    actor('TBox_Field_Iron', 124, [4150.0, 0.0, 4100.0], DropActor='Armor_170_Head'),
]


def shop(name: str, items: list[tuple[str, bool, int]], table_name: str = 'Normal') -> bytes:
    """An NPC's actor pack with its shop list (.bshop): one table of (item, ItemLookGetFlg, ItemAdjustPrice)."""
    table: dict[str, object] = {'ColumnNum': len(items)}
    for i, (item, look_get, adjust) in enumerate(items, 1):
        table |= {f'ItemName{i:03d}': item, f'ItemLookGetFlg{i:03d}': look_get, f'ItemAdjustPrice{i:03d}': adjust}
    plist = ParamList({'Header': {'TableNum': 1, 'Table01': table_name}, table_name: table})
    return sarc({f'Actor/ShopData/{name}.bshop': aamp(plist)})


def dlc_rebuy(extracted: Path) -> None:
    """A shop that re-sells, on its DLC table, a piece the DLC brings (the game's AoC_Additional_Shop)."""
    rebuy = shop(
        'Npc_Rebuy', [('Armor_175_Lower', True, 0), ('Armor_999_Dyed', True, 0)], table_name='AoC_Additional_Shop'
    )
    (extracted / 'romfs/Actor/Pack/Npc_Rebuy.sbactorpack').write_bytes(rebuy)


def shrine(name: str, *drops: str) -> bytes:
    objs = [actor('TBox_Dungeon_Stone', i, [0.0, 0.0, 0.0], DropActor=d) for i, d in enumerate(drops)]
    return sarc({f'Map/CDungeon/{name}/{name}_Static.smubin': byml({'Objs': objs}), 'Other.txt': b''})


ICON = b'FRES' + bntx([Texture('Icon', RGBA, 1, 1, b'\1\2\3\4')])
OUTFIT_FILES = {
    'romfs/Actor/ActorInfo.product.sbyml': byml({'Actors': ACTORS}),
    'romfs/Actor/Pack/Npc_Shop_A.sbactorpack': shop(
        'Npc_Shop_A', [('Armor_001_Upper', False, 10), ('Item_Fruit_A', False, 0), ('Armor_200_Head', True, 0)]
    ),
    'romfs/Actor/Pack/Npc_oasis050_2.sbactorpack': shop('Npc_oasis050_2', [('Armor_001_Head', False, -100)]),
    'romfs/Actor/Pack/NPC_Unnamed.sbactorpack': shop('NPC_Unnamed', [('Armor_001_Head', False, 0)]),
    'romfs/Actor/Pack/Npc_DressFairy_00.sbactorpack': shop('Npc_DressFairy_00', [('Armor_002_Upper', False, 0)]),
    'romfs/Actor/Pack/Item_Amiibo_DropTable_002.sbactorpack': sarc(
        {'Actor/DropTable/Item_Amiibo_DropTable_002.bdrop': drop_table({'Normal': ['Armor_200_Head', 'Item_Fruit_A']})}
    ),
    'romfs/Actor/Pack/Item_Amiibo_DropTable_012.sbactorpack': sarc(
        {'Actor/DropTable/Item_Amiibo_DropTable_012.bdrop': drop_table({'Rare': ['Armor_181_Head']})}
    ),
    'romfs/Actor/Pack/Npc_Food.sbactorpack': shop('Npc_Food', [('Item_Fruit_A', False, 0)]),
    'romfs/Actor/Pack/Npc_Broken.sbactorpack': b'not an archive',
    'romfs/Actor/Pack/Npc_Plain.sbactorpack': sarc({'Actor/Plain.bxml': b''}),
    'aoc1/Actor/Pack/Npc_Dlc.sbactorpack': shop('Npc_Dlc', [('Armor_175_Lower', False, 0)]),
    'aoc1/Actor/Pack/Npc_Shop_A.sbactorpack': shop('Npc_Shop_A', [('Armor_181_Head', False, 0)]),
    'romfs/Pack/Dungeon000.pack': shrine('Dungeon000', 'Armor_005_Head', 'Item_Fruit_A', 'Armor_999_Head'),
    'aoc1/Pack/Dungeon006.pack': shrine('Dungeon006', 'Armor_181_Head'),
    'romfs/Event/Qst_Main.sbeventpack': event_pack({'Qst_Main': flow('Qst_Main', 'Armor_116_Upper')}),
    'romfs/Event/Qst_NoLog.sbeventpack': event_pack({'Qst_NoLog': flow('Qst_NoLog', 'Armor_170_Head')}),
    'romfs/Event/Npc_Shop_A.sbeventpack': event_pack({'Npc_Shop_A': flow('Npc_Shop_A', 'Armor_005_Head')}),
    'romfs/Event/Demo001.sbeventpack': event_pack({'Demo001': flow('Demo001', 'Armor_001_Head')}),
    'romfs/UI/StockItem/Armor_001_Upper.sbitemico': ICON,
    'romfs/UI/StockItem/Armor_200_Icon.sbitemico': ICON,
    'romfs/UI/StockItem/Armor_116_Upper.sbitemico': b'BNTX broken',
}
