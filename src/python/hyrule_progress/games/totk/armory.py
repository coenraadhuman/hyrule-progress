"""Tears of the Kingdom's armor pieces and their upgrade levels: RSDB/PouchActorInfo (PouchCategory Armor; each Great
Fairy upgrade is its own actor, ArmorNextRankActor), each actor pack's ArmorParam and EnhancementMaterial, and the
sets whose pieces together give a set bonus (SeriesArmorEffectParamList)."""

import re

from ...core.effects import EffectNames
from . import gamefiles
from .gamefiles import basename
from .gamehash import mmh3

SLOTS = {'Head': 'head', 'Upper': 'body', 'Lower': 'legs'}
MAX_LEVELS = 6  # a piece and its upgrades
EFFECT_TEXT = 'StaticMsg/Buff'  # the effects' names, by the armor's own ArmorEffectType where they agree
# ArmorEffectType -> the name StaticMsg/Buff files it under
EFFECT_ALIASES = {
    'EnableUseSwordBeam': 'SwordBeamUp',
    'NightGlow': 'StalDisguise',
    'ClimbSpeedUpOnlyHorizontaly': 'ClimbSpeedUp',
}
SET_BONUSES = 'GameParameter/SeriesArmorEffectParamList/Default.game__equipment__SeriesArmorEffectParamList.bgyml'


def pack_params(rf, actor):
    """(ArmorParam, EnhancementMaterial) of an actor pack; either may be {}."""
    path = f'Pack/Actor/{actor}.pack.zs'
    if path not in rf.files:
        return {}, {}
    files = gamefiles.sarc(rf.read(path))
    armor = next((gamefiles.byml(d) for n, d in files.items() if n.startswith('Component/ArmorParam/')), {})
    table = next((gamefiles.byml(d) for n, d in files.items() if n.startswith('GameParameter/GameParameterTable/')), {})
    ref = ((table or {}).get('Components') or {}).get('EnhancementMaterial', '').lstrip('?')
    enh = gamefiles.byml(files[ref]) if ref in files else {}
    return armor or {}, enh or {}


def armor_number(actor):
    """'Armor_1043_Head' -> '1043' (None for an armor actor without a number)."""
    m = re.match(r'Armor_(\d+)', actor)
    return m.group(1) if m else None


class Armory:
    """The armor in the game files, named in the game text's language."""

    def __init__(self, rf, text):
        self.rf = rf
        self.items = text.file('ActorMsg/PouchContent')
        self.effects = EffectNames(text.file(EFFECT_TEXT), EFFECT_ALIASES)
        rows = gamefiles.byml(rf.read(rf.newest('RSDB/PouchActorInfo.', '.byml.zs')))
        self.armor = {r['__RowId']: r for r in rows if r.get('PouchCategory') == 'Armor'}
        self.next = {a: basename(r.get('ArmorNextRankActor', '')) for a, r in self.armor.items()}
        self.bonus_sets = {s['SeriesName'] for s in gamefiles.byml(rf.read(SET_BONUSES))['SeriesArmorEffectList']}

    def name(self, actor):
        return (self.items.get(f'{actor}_Name') or '').strip()

    def price(self, actor):
        """What a shop asks for a piece before its own price offset (0 when the game has none)."""
        return self.armor.get(actor, {}).get('BuyingPrice') or 0

    def item_id(self, actor):
        """Some materials are named, and kept in the inventory, as the picked-up actor (Item_Plant_O ->
        Item_PlantGet_O, Animal_Fish_M -> Item_FishGet_M)."""
        alt = re.sub(r'^(?:Item|Animal)_([A-Za-z]+)_', r'Item_\1Get_', actor)
        return alt if not self.name(actor) and self.name(alt) else actor

    def pieces(self):
        """Each piece once, in the game's order (by armor number), with its upgrades as its levels."""
        upgraded = set(filter(None, self.next.values()))
        pieces, names = [], set()
        for base in sorted(self.armor, key=lambda a: (int(armor_number(a) or 1e9), a)):
            name, slot = self.name(base), SLOTS.get(base.rsplit('_', 1)[-1])
            if base in upgraded or not name or not slot or name in names:
                continue  # an upgrade, a hood-down variant (_B), an unused piece, or a second copy of a name
            names.add(name)
            pieces.append(self._piece(base, name, slot, len(pieces)))
        return pieces

    def _chain(self, base):
        chain = [base]
        while self.next.get(chain[-1]) in self.armor and len(chain) < MAX_LEVELS:
            chain.append(self.next[chain[-1]])
        return chain

    def _piece(self, base, name, slot, sort):
        chain = self._chain(base)
        params = [pack_params(self.rf, a) for a in chain]
        series = params[0][0].get('SeriesName') or ''
        price = self.price(base)
        return {
            'id': base,
            'name': name,
            'slot': slot,
            'series': series,
            'sort': sort,
            'effect': self.effects.label(self.armor[base].get('ArmorEffectType')),
            'bonus': series in self.bonus_sets,
            'price': price if price > 0 else None,
            'levels': [self._level(a, params[i - 1][1] if i else None) for i, a in enumerate(chain)],
            'sources': [],
        }

    def _level(self, actor, upgrade):
        """A level and what it takes to reach it from the level below (`upgrade`: that level's
        EnhancementMaterial; None for the piece itself)."""
        mats = [self._material(m) for m in (upgrade or {}).get('Items') or []]
        rupees = (upgrade or {}).get('Price') or None
        return {'actor': actor, 'flag': mmh3(f'IsGet.{actor}'), 'mats': mats, 'rupees': rupees}

    def _material(self, item):
        actor = self.item_id(basename(item.get('Actor', '')))
        return [actor, self.name(actor) or actor, item.get('Number', 1)]
