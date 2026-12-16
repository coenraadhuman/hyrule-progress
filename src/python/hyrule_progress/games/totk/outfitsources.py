"""Where to get Tears of the Kingdom's armor: the ShopParam goods lists in the shopkeepers' and Bargainer statues'
actor packs, placed where those actors stand on the map, and the armor chests of map_data.json."""

import re
import struct
from typing import NamedTuple

from . import gamefiles
from .gamefiles import basename
from .mapactors import SHOP_ACTORS

TOWN_CATEGORIES = ('City', 'District', 'Stable')  # LocationArea kinds a shop is named after
NEAR_TOWN = 300  # a shop this close to a town or stable is named after it
MARKER_KINDS = ('locations', 'caves', 'wells', 'chasms', 'shrines')  # map_data.json places to name a spot by
UNREADABLE = (KeyError, IndexError, ValueError, struct.error)  # what a damaged game file can raise when read


class Goods(NamedTuple):
    """A piece of armor on a shop's list. `rebuy`: on sale once you've found it yourself (ReleaseRequirements
    IsCheckGetFlag alone: the Hateno fashion shop's second list, most Bargainer statue goods); `later`: added to the
    stock later (a ReleaseGameData flag)."""

    item: str
    rebuy: bool
    later: bool
    price_offset: int
    currency: str


def p3(t):
    t = t if isinstance(t, (list, tuple)) else [t['x'], t['y'], t['z']]
    return [round(t[0], 1), round(t[1], 1), round(t[2], 1)]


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


class Places:
    """A spot on the map in words: the nearest town or stable for a shop, else the nearest named place."""

    def __init__(self, rf, text, map_data):
        names = text.merged('LocationMsg/Location', 'LocationMsg/Dungeon')
        self.towns = [town for field in ('MainField', 'MinusField') for town in _towns(rf, field, names)]
        self.markers = [
            (o['display_name'], p3(o['position']))
            for k in MARKER_KINDS
            for o in map_data.get(k, [])
            if o.get('display_name')
        ]

    def near(self, pt):
        return _closest(self.markers, pt)

    def shop(self, pt):
        towns = [m for m in self.towns if _d2(m, pt) < NEAR_TOWN**2]
        return _closest(towns or self.markers, pt)


def _towns(rf, field, names):
    area = gamefiles.byml(rf.read(f'Banc/{field}/LocationArea/{field}.locationarea.byml.zs')) or {}
    for entry in (e for cat in TOWN_CATEGORIES for e in area.get(cat) or []):
        name = names.get(basename(entry['LocationName']))
        if entry.get('Trans') and name:
            yield name, p3(entry['Trans'][0])


def _d2(mark, pt):
    return (mark[1][0] - pt[0]) ** 2 + (mark[1][2] - pt[2]) ** 2 + (mark[1][1] - pt[1]) ** 2


def _closest(marks, pt):
    best = min(marks, key=lambda m: _d2(m, pt), default=None)
    return best[0] if best else ''


def _key(source):
    """One source per kind, seller, place and first spot."""
    return source['type'], source.get('who'), source.get('place'), tuple(next(iter(source.get('points') or []), ()))


class Sources:
    """Where to get each piece: its 'sources', first-time ones first."""

    def __init__(self, armory, places, npcs, pieces):
        self.armory, self.places, self.npcs = armory, places, npcs
        self.pieces = pieces
        self.by_actor = {level['actor']: p for p in pieces for level in p['levels']}

    def add(self, actor, source):
        piece = self.by_actor.get(actor)
        if piece is not None and all(_key(s) != _key(source) for s in piece['sources']):
            piece['sources'].append(source)

    def add_shops(self, shops, placed):
        """Shopkeepers where they stand; the Bargainer statues sell (nearly) the same goods: one source per piece,
        with every statue on the map."""
        statues = {a: shops[a] for a in shops if not a.startswith('Npc_')}
        for actor in (a for a in shops if a not in statues):
            points = [p3(t) for t in placed.get(actor, [])[:4]]
            where = ' · '.join(dict.fromkeys(w for w in map(self.places.shop, points) if w))
            self._sell(self._shopkeeper(actor), where, points, shops[actor])
        points = [p3(t) for a in statues for t in placed.get(a, [])[:1]]
        self._sell('Bargainer Statue', '', points, _first_of_each(statues.values()))

    def add_chests(self, map_data):
        """Treasure chests with armor inside (sky, surface, caves and the Depths)."""
        for chest in (o for o in map_data.get('armor_chests', []) if o.get('drop')):
            pt = p3(chest['position'])
            self.add(chest['drop'], {'type': 'chest', 'place': self.places.near(pt), 'points': [pt]})

    def sort(self):
        """First-time sources first; shops that only sell again what you've found go last."""
        for p in self.pieces:
            p['sources'].sort(key=lambda s: {'chest': 0, 'shop': 1}[s['type']] + (2 if s.get('rebuy') else 0))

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
