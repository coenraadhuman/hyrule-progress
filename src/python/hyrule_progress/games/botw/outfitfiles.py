"""What Breath of the Wild's files say about where its armor comes from: the shops' lists (Actor/ShopData/*.bshop in
the NPC actor packs), the chests inside shrines (Pack/DungeonNNN.pack) and the amiibo rune's drop tables
(Item_Amiibo_DropTable_NNN)."""

from typing import NamedTuple

from ...core.gamefiles import UNREADABLE
from . import droptables, gamefiles
from .build_mapdata import crc

ARMOR = 'Armor_'
AMIIBO_DROPS = 'Item_Amiibo_DropTable_'  # what the amiibo rune brings: one such actor's drop table per figure


class Goods(NamedTuple):
    """A piece on a shop's list: `rebuy` when it is sold only once you've found it yourself (ItemLookGetFlg:
    Rhondson, Grant, Natie, ...); `adjust` is added to its price."""

    item: str
    rebuy: bool = False
    adjust: int = 0


def amiibo_drops(rf, actors):
    """The pieces the amiibo rune can bring: what every amiibo drop table lists."""
    packs = (droptables.pack(rf, a) for a in actors if a.startswith(AMIIBO_DROPS))
    return {item for files in packs for items in droptables.tables(files).values() for item in items}


def shop_lists(rf, log):
    """{shop actor: [Goods, ...]} from every NPC's .bshop."""
    out = {}
    for actor, pack in _npc_packs(rf):
        try:
            files = gamefiles.sarc(pack.read_bytes())
        except UNREADABLE as e:
            log(f'outfits: no shop list in {actor}: {type(e).__name__}: {e}')
            continue
        shop = next((data for name, data in files.items() if name.endswith('.bshop')), None)
        goods = _armor_goods(shop) if shop else []
        if goods:
            out[actor] = goods
    log(f'outfits: {len(out)} shops sell armor')
    return out


def _npc_packs(rf):
    packs = sorted(rf.base.glob('Actor/Pack/Npc_*.sbactorpack')) + sorted(rf.base.glob('Actor/Pack/NPC_*.sbactorpack'))
    for a in rf.aoc:
        packs += sorted((a / 'Actor' / 'Pack').glob('Npc_*.sbactorpack'))
    seen = set()
    for p in packs:
        actor = p.name.removesuffix('.sbactorpack')
        if actor.lower() not in seen:
            seen.add(actor.lower())
            yield actor, p


def _armor_goods(shop):
    objs = gamefiles.aamp(shop)
    header = objs.get(crc('Header'), {})
    tables = (objs.get(crc(header.get(crc(f'Table{t:02d}')) or ''), {}) for t in _count(header, 'TableNum'))
    rows = ((table, i) for table in tables for i in _count(table, 'ColumnNum'))
    goods = (Goods(o.get(crc(f'ItemName{i:03d}')), *_terms(o, i)) for o, i in rows)
    return [g for g in goods if isinstance(g.item, str) and g.item.startswith(ARMOR)]


def _count(obj, key):
    return range(1, (obj.get(crc(key)) or 0) + 1)


def _terms(table, i):
    return bool(table.get(crc(f'ItemLookGetFlg{i:03d}'))), table.get(crc(f'ItemAdjustPrice{i:03d}')) or 0


def shrine_chests(rf):
    """[(shrine id DungeonNNN, armor actor)] of the chests inside shrines (DLC shrines included)."""
    packs = {f'Pack/{p.name}' for p in rf.base.glob('Pack/Dungeon*.pack')}
    for a in rf.aoc:
        packs |= {f'Pack/{p.name}' for p in (a / 'Pack').glob('Dungeon*.pack')}
    return [(rel.rsplit('/', 1)[1].removesuffix('.pack'), drop) for rel in sorted(packs) for drop in _drops(rf, rel)]


def _drops(rf, rel):
    sections = (data for n, data in rf.pack(rel).items() if n.endswith(('_Static.smubin', '_Dynamic.smubin')))
    objs = (o for data in sections for o in gamefiles.byml(data).get('Objs', []))
    return [d for d in map(dropped, objs) if d.startswith(ARMOR)]


def dropped(obj):
    return (obj.get('!Parameters') or {}).get('DropActor') or ''
