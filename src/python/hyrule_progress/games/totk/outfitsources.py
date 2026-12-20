"""Where to get Tears of the Kingdom's armor: the ShopParam goods lists in the shopkeepers' and Bargainer statues'
actor packs, placed where those actors stand on the map, and the armor chests of map_data.json."""

import re
from typing import NamedTuple

from ...core import outfitsources as shared
from ...core.gamefiles import UNREADABLE
from ...core.spots import point
from . import gamefiles
from .gamefiles import basename
from .mapactors import SHOP_ACTORS

TOWN_CATEGORIES = ('City', 'District', 'Stable')  # LocationArea kinds a shop is named after
NEAR_TOWN = 300  # a shop this close to a town or stable is named after it
MARKER_KINDS = ('locations', 'caves', 'wells', 'chasms', 'shrines')  # map_data.json places to name a spot by


class Goods(NamedTuple):
    """A piece of armor on a shop's list. `rebuy`: on sale once you've found it yourself (ReleaseRequirements
    IsCheckGetFlag alone: the Hateno fashion shop's second list, most Bargainer statue goods); `later`: added to the
    stock later (a ReleaseGameData flag)."""

    item: str
    rebuy: bool
    later: bool
    price_offset: int
    currency: str


def shop_lists(rf, log):
    """{shop actor: [Goods]} of every shopkeeper and Bargainer statue selling armor."""
    out = {}
    for path in rf.find('Pack/Actor/', '.pack.zs'):
        actor = basename(path)
        goods = _armor_goods(rf, path, log) if actor.startswith(SHOP_ACTORS) else []
        if goods:
            out[actor] = goods
    log(f'outfits: {len(out)} shops sell armor')
    return out


def _armor_goods(rf, path, log):
    try:
        files = gamefiles.sarc(rf.read(path))
    except UNREADABLE as e:  # one damaged pack: the other shops still count
        log(f'outfits: cannot read {path}: {e}')
        return []
    param = next((d for n, d in files.items() if n.startswith('Component/ShopParam/')), None)
    if param is None:
        return []
    return [g for g in map(_goods, gamefiles.byml(param).get('GoodsList') or []) if g]


def _goods(entry):
    item = basename(entry.get('Actor', ''))
    if not item.startswith('Armor_'):
        return None
    req = entry.get('ReleaseRequirements') or {}
    later = bool(req.get('IsCheckReleaseGameData') and req.get('ReleaseGameData'))
    rebuy = bool(req.get('IsCheckGetFlag')) and not later
    return Goods(item, rebuy, later, entry.get('PriceOffset') or 0, entry.get('Currency') or 'Rupee')


def places(rf, text, map_data):
    """Spots in words: the towns and stables (LocationArea) and the named places of map_data.json."""
    names = text.merged('LocationMsg/Location', 'LocationMsg/Dungeon')
    towns = [town for field in ('MainField', 'MinusField') for town in _towns(rf, field, names)]
    markers = [
        (o['display_name'], point(o['position']))
        for k in MARKER_KINDS
        for o in map_data.get(k, [])
        if o.get('display_name')
    ]
    return shared.Places(towns, markers, NEAR_TOWN)


def _towns(rf, field, names):
    area = gamefiles.byml(rf.read(f'Banc/{field}/LocationArea/{field}.locationarea.byml.zs')) or {}
    for entry in (e for cat in TOWN_CATEGORIES for e in area.get(cat) or []):
        name = names.get(basename(entry['LocationName']))
        if entry.get('Trans') and name:
            yield name, point(entry['Trans'][0])


class Sources(shared.Sources):
    """Where to get each piece: the shops and the armor chests."""

    def __init__(self, armory, places, npcs, pieces):
        super().__init__(pieces)
        self.armory, self.places, self.npcs = armory, places, npcs

    def add_shops(self, shops, placed):
        """Shopkeepers where they stand; the Bargainer statues sell (nearly) the same goods: one source per piece,
        with every statue on the map."""
        statues = {a: shops[a] for a in shops if not a.startswith('Npc_')}
        for actor in (a for a in shops if a not in statues):
            points = [point(t) for t in placed.get(actor, [])[:4]]
            where = ' · '.join(dict.fromkeys(w for w in map(self.places.shop, points) if w))
            self._sell(self._shopkeeper(actor), where, points, shops[actor])
        points = [point(t) for a in statues for t in placed.get(a, [])[:1]]
        self._sell('Bargainer Statue', '', points, _first_of_each(statues.values()))

    def add_chests(self, map_data):
        """Treasure chests with armor inside (sky, surface, caves and the Depths)."""
        for chest in (o for o in map_data.get('armor_chests', []) if o.get('drop')):
            pt = point(chest['position'])
            self.add(chest['drop'], {'type': 'chest', 'place': self.places.near(pt), 'points': [pt]})

    def _shopkeeper(self, actor):
        group = re.sub(r'_[A-Za-z]+\d*$', '', actor)
        return self.armory.name(actor) or self.npcs.get(f'{actor}_Name') or self.npcs.get(f'{group}_Name') or ''

    def _sell(self, who, where, points, goods):
        for g in goods if who else []:
            price = self.armory.price(g.item) + g.price_offset
            self.add(
                g.item,
                {
                    'type': 'shop',
                    'who': who,
                    'place': where,
                    'points': points,
                    'price': price if price > 0 else None,
                    'currency': 'poe' if g.currency == 'MinusRupee' else 'rupee',
                    'rebuy': g.rebuy,
                    'later': g.later,
                },
            )


def _first_of_each(goods_lists):
    first = {}
    for goods in goods_lists:
        for g in goods:
            first.setdefault(g.item, g)
    return list(first.values())
