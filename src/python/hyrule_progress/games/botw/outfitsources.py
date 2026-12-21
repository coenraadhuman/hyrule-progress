"""Where to get each Breath of the Wild armor piece, from the game files:
- shops: the shop lists (Actor/ShopData/*.bshop in the NPC actor packs) and the armor shop mannequins placed on
  the map (Mannequin_*, EquipArmorName1, linked ForSale to the shopkeeper);
- treasure chests on the map (TBox_*, DropActor) and inside shrines (Pack/DungeonNNN.pack);
- what the amiibo rune brings (the Item_Amiibo_DropTable_NNN drop tables);
- quest rewards and people's gifts: the event flows that hand a piece out (eventflows.py)."""

import re

from ...core import outfitsources as shared
from ...core.spots import point
from .armory import clean
from .mapsections import static_doc
from .outfitfiles import ARMOR, Goods, dropped

# the four Great Fairies' upgrade shops: Npc_DressFairy_<n> upgrades to ★n+1 (and needs n+1 fairies restored)
FAIRY_SHOPS = {f'Npc_DressFairy_0{i}' for i in range(4)}
# places a shop is named after when it's close to one (else the nearest place of any kind)
TOWN_ICONS = {'Village', 'Hatago', 'Labo', 'CheckPoint'}
NEAR_TOWN = 350  # a shop or chest this close to a town, stable or lab is named after it
NPC_SPOTS = 3  # where a person stands, at most
SHOP_SPOTS = 8  # where a shop stands, at most (Kilton's shop moves around: all of its spots)


def flat(pt):
    """A point at height 0: Rito Village's shops sit high up its tower, too far above the town for a 3D distance."""
    return (pt[0], 0, pt[2])


class Landmarks:
    """The location markers: the place a shop or chest is named after, and where each shrine is."""

    def __init__(self, rf, text):
        names = text.file('StaticMsg/LocationMarker')
        static = static_doc(rf)
        located = [
            (m['MessageID'], m.get('Icon'), point(m['Translate']))
            for m in static.get('LocationMarker', []) + static.get('LocationPointer', [])
            if m.get('MessageID') and 'Translate' in m
        ]
        self.shrines = {}
        for mid, _, pt in (m for m in located if m[1] == 'Dungeon'):
            self.shrines.setdefault(mid, pt)
        named = [(names[mid], icon, flat(pt)) for mid, icon, pt in located if icon != 'Dungeon' and names.get(mid)]
        towns = [(name, pt) for name, icon, pt in named if icon in TOWN_ICONS]
        self.places = shared.Places(towns, [(name, pt) for name, _, pt in named], NEAR_TOWN)

    def place(self, pt):
        return self.places.shop(flat(pt))

    def places_of(self, pts):
        return ' · '.join(w for w in dict.fromkeys(map(self.place, pts)) if w)


class Sources(shared.Sources):
    """Where to get each piece: shops, chests, quests, people's gifts and amiibo."""

    def __init__(self, armory, landmarks, objs):
        super().__init__(armory.pieces())
        self.armory, self.landmarks, self.objs = armory, landmarks, objs
        self.npc_at = {}
        for o in (o for o in objs if o['UnitConfigName'].lower().startswith('npc_') and 'Translate' in o):
            self.npc_at.setdefault(o['UnitConfigName'].lower(), []).append(point(o['Translate']))

    def add_shops(self, shops):
        """The shopkeepers' lists (not the Great Fairies' upgrades), then the mannequins on display."""
        for actor in (a for a in shops if a not in FAIRY_SHOPS):
            for goods in shops[actor]:
                self._sell(actor, goods)
        by_hash = {o.get('HashId'): o for o in self.objs}
        for o in (o for o in self.objs if o['UnitConfigName'].startswith('Mannequin_')):
            keeper = next((by_hash.get(link.get('DestUnitHashId')) for link in _for_sale(o)), None)
            item = (o.get('!Parameters') or {}).get('EquipArmorName1')
            if item and keeper:
                spots = self._spots(keeper['UnitConfigName'], NPC_SPOTS) or [point(o['Translate'])]
                self._sell(keeper['UnitConfigName'], Goods(item), spots)

    def add_chests(self, shrine_drops, dungeons):
        """Treasure chests on the map (DLC ones included), then inside shrines (`dungeons`: the shrines' names)."""
        for o in (o for o in self.objs if o['UnitConfigName'].startswith('TBox_') and 'Translate' in o):
            if dropped(o).startswith(ARMOR):
                pt = point(o['Translate'])
                self.add(dropped(o), {'type': 'chest', 'place': self.landmarks.place(pt), 'points': [pt]})
        for did, item in shrine_drops:
            pt = self.landmarks.shrines.get(did)
            self.add(item, {'type': 'shrine', 'place': clean(dungeons.get(did)) or did, 'points': [pt] if pt else []})

    def add_gifts(self, gifts, quests):
        """`gifts`: {piece: the event flows that hand it out}, each named after its quest (in `quests`, by id) or
        the person; a flow that is neither (a cutscene's) is left out."""
        for item, flows in gifts.items():
            for src in filter(None, (self._flow_source(f, quests) for f in flows)):
                self.add(item, src)

    def add_amiibo(self, drops):
        for p in (p for p in self.pieces if p['id'] in drops):
            self.add(p['id'], {'type': 'amiibo'})

    def _flow_source(self, flow, quests):
        if flow in quests:
            return {'type': 'quest', 'quest': flow, 'text': quests[flow]}
        who, pts = self.armory.name(flow), self._spots(flow, NPC_SPOTS)
        return who and {'type': 'gift', 'who': who, 'place': self.landmarks.places_of(pts), 'points': pts}

    def _spots(self, actor, most):
        return self.npc_at.get(actor.lower(), [])[:most]

    def _mark_dlc(self, actor):
        piece = self.by_actor.get(actor)
        if piece is not None:
            piece['dlc'] = True

    def _sell(self, actor, goods, spots=None):
        if goods.dlc:
            self._mark_dlc(goods.item)
        # a second copy of a shopkeeper for later in the game (Npc_oasis050_2: Rhondson in Tarrey Town) has no name
        # of its own; copies without any name are left out
        who = self.armory.name(actor) or self.armory.name(re.sub(r'_\d+$', '', actor))
        pts = spots or self._spots(actor, SHOP_SPOTS)
        price = self.armory.price(goods.item) + goods.adjust
        source = {'type': 'shop', 'who': who, 'place': self.landmarks.places_of(pts), 'points': pts}
        if who:
            self.add(goods.item, source | {'price': price if price > 0 else None, 'rebuy': goods.rebuy})


def _for_sale(mannequin):
    return (link for link in mannequin.get('LinksToObj') or [] if link.get('DefinitionName') == 'ForSale')
