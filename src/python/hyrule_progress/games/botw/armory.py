"""Breath of the Wild's armor (Actor/ActorInfo.product.sbyml, profiles ArmorHead / ArmorUpper / ArmorLower): each
piece with its upgrade levels (armorNextRankName: each Great Fairy upgrade is its own actor), the materials each
upgrade takes, its set and effect, named in the game text's language."""

import unicodedata

from ...core.effects import EffectNames
from . import gamefiles
from .build_mapdata import crc

SLOTS = {'ArmorHead': 'head', 'ArmorUpper': 'body', 'ArmorLower': 'legs'}
MAX_LEVELS = 6  # a piece and its upgrades
MAX_MATERIALS = 5  # normal0ItemName01..05: what an upgrade takes
EFFECT_TEXT = 'StaticMsg/SpecialStatus'  # the effects' names: <name>_Name
# armorEffectEffectType -> the name StaticMsg/SpecialStatus files it under, where they differ
EFFECT_ALIASES = {
    'ResistBurn': 'Fireproof',
    'SwimSpeed': 'SwimSpeedUp',
    'ClimbSpeed': 'ClimbSpeedUp',
    'ResistAncient': 'ReduceAncientEnemyDamge',
    'SandMove': 'SandMoveSpeedUp',
    'SnowMove': 'SnowMovingSpeed',
    'BeamPowerUp': 'Cb_MasterSwordPowUp',
}
HIDDEN_TEXT = ('Cc', 'Co', 'Cs')  # control and private-use characters: icons, ruby tags


def clean(s):
    """Game text without control and private-use characters."""
    return ''.join(c for c in (s or '') if unicodedata.category(c) not in HIDDEN_TEXT).strip()


class Armory:
    """The armor in the game files, named in the game text's language."""

    def __init__(self, rf, text):
        self.names = text.folder('ActorType')
        effects = {label.removesuffix('_Name'): clean(t) for label, t in text.file(EFFECT_TEXT).items()}
        self.effects = EffectNames(effects, EFFECT_ALIASES)
        self.flags = rf.flags()
        info = gamefiles.byml(rf.read('Actor/ActorInfo.product.sbyml'))['Actors']
        self.actors = [a['name'] for a in info]
        self.armor = {a['name']: a for a in info if a.get('profile') in SLOTS}

    def name(self, actor):
        return clean(self.names.get(f'{actor}_Name')) or ''

    def price(self, actor):
        """What a shop asks for a piece before its own price adjustment (0 when the game has none)."""
        return self.armor.get(actor, {}).get('itemBuyingPrice') or 0

    def pieces(self):
        """Each piece once, in the game's order, with its upgrades as its levels."""
        upgraded = {a['armorNextRankName'] for a in self.armor.values() if a.get('armorNextRankName')}
        pieces, names = [], set()
        for base in sorted(self.armor, key=lambda a: self.armor[a].get('sortKey', 0)):
            name = self.name(base)
            if base in upgraded or f'IsGet_{base}' not in self.flags or not name or name in names:
                continue  # an upgrade, a hood-down variant, an unused test piece, or a second copy of a name
            names.add(name)
            pieces.append(self._piece(base, name))
        return pieces

    def _chain(self, base):
        chain = [base]
        while self.armor.get(chain[-1], {}).get('armorNextRankName') in self.armor and len(chain) < MAX_LEVELS:
            chain.append(self.armor[chain[-1]]['armorNextRankName'])
        return chain

    def _piece(self, base, name):
        a, chain = self.armor[base], self._chain(base)
        price = self.price(base)
        return {
            'id': base,
            'name': name,
            'slot': SLOTS[a['profile']],
            'series': a.get('seriesArmorSeriesType') or '',
            'sort': a.get('sortKey', 0),
            'effect': self.effects.label(a.get('armorEffectEffectType')),
            'bonus': bool(a.get('seriesArmorEnableCompBonus')),
            'price': price if price > 0 else None,
            'levels': [self._level(base, [])] + [self._level(act, self._materials(act)) for act in chain[1:]],
            'sources': [],
            'iconActor': a.get('itemUseIconActorName') or base,
        }

    def _level(self, actor, mats):
        """A level, and `mats`: what it takes to reach it from the level below (nothing for the piece itself)."""
        flag = f'IsGet_{actor}'
        return {'actor': actor, 'flag': crc(flag) if flag in self.flags else None, 'mats': mats}

    def _materials(self, actor):
        a = self.armor[actor]
        slots = range(1, MAX_MATERIALS + 1)
        items = ((a.get(f'normal0ItemName{j:02d}'), a.get(f'normal0ItemNum{j:02d}', 1)) for j in slots)
        return [[item, self.name(item) or item, n] for item, n in items if item and not item.startswith('Armor_')]
