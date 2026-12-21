"""What Breath of the Wild's placed actors give the map, each by its name (UnitConfigName): the Zora monuments,
Malanya, the Great Fairies, Hinoxes, Taluses and Moldugas, Lynels and the treasure chests by what's inside; and the
game's name for an actor (the ActorType texts)."""

import itertools
import re
from collections.abc import Callable, Collection
from dataclasses import dataclass

from ...core.spots import pos
from .chesthints import chest_hint
from .gamefiles import crc
from .mapsections import Links

# Placed enemies tracked once each (the DLC's monster medals keep a flag per actor: MainField_IsDefeat_<actor>_<id>)
BOSSES = (('Enemy_Giant', 'hinoxes'), ('Enemy_Golem', 'taluses'), ('Enemy_Sandworm', 'moldugas'))
BOSS_PREFIXES = tuple(prefix for prefix, _ in BOSSES)
ZORA_MONUMENT = re.compile(r'FldObj_RockZoraRelief_A_M_(\d\d)_ma')  # ZoraRelief_Check_NN: monument NN was read
KINDS = (
    'great_fairies',
    'hinoxes',
    'taluses',
    'moldugas',
    'lynels',
    'armor_chests',
    'treasure_chests',
    'horse_gods',
    'zora_monuments',
)
GENERIC = ('Obj', 'Enemy', 'Npc', 'Item')  # never a name of its own


def _tries(a):
    tries = [a, a.replace('Put', '', 1)]
    return [*tries, a[4:]] if a.startswith('Obj_') else tries


def _shorter(n):
    while '_' in n:
        n = n.rsplit('_', 1)[0]
        if n not in GENERIC:
            yield n


class ActorNames:
    """The game's name for an actor (its ActorType text). A variant without a name of its own takes the name of the
    actor it varies: Enemy_Giant_Bone_AllDay (the Stalnox that stays up by day) is Enemy_Giant_Bone, and a single
    Obj_AncientArrow_A_01 from a chest is AncientArrow."""

    def __init__(self, actors):
        self.actors = actors

    def __call__(self, a):
        tries = _tries(a)
        for n in itertools.chain(tries, (s for t in tries for s in _shorter(t))):
            if f'{n}_Name' in self.actors:
                return self.actors[f'{n}_Name']
        return None


@dataclass(frozen=True)
class PlacedActors:
    """The map's entries for the placed actors, by kind. `name`: an ActorNames; `links`: who links to what (for the
    chests' hints); `monuments`: the Zora monuments' text; `dlc`: the HashIds of the actors only the DLC adds."""

    name: Callable
    flags: Collection[str]
    links: Links
    monuments: dict
    dlc: frozenset = frozenset()

    def entries(self, objs):
        data = {k: [] for k in KINDS}
        for o in objs:
            found = self._entry(o) if o.get('Translate') is not None else None
            if found:
                data[found[0]].append(found[1])
        data['zora_monuments'].sort(key=lambda o: o['number'])
        return data

    def _flag(self, name):
        return crc(name) if name in self.flags else None

    def _entry(self, o):
        u = o['UnitConfigName']
        return next((make(o) for test, make in self._makers() if test(u)), None)

    def _makers(self):
        return (
            (ZORA_MONUMENT.fullmatch, self._monument),
            (lambda u: u.startswith('HorseGod'), self._horse_god),
            (lambda u: u.startswith('Npc_DressFairy_'), self._fairy),
            (lambda u: u.startswith(BOSS_PREFIXES), self._boss),
            (lambda u: u.startswith('Enemy_Lynel'), self._lynel),
            (lambda u: u.startswith('TBox_'), self._chest),
        )

    def _monument(self, o):
        u = o['UnitConfigName']
        n = int(u.rsplit('_', 2)[1])
        title = (self.monuments.get(f'Talk_ZoraRelief_Mess_{n:02d}') or '').split('\n', 1)[0].strip()
        done = self._flag(f'ZoraRelief_Check_{n:02d}')
        entry = {'display_name': title or None, 'number': n, 'position': pos(o['Translate']), 'actor': u}
        return 'zora_monuments', entry | {'completion_hash': done}

    def _horse_god(self, o):
        # Malanya, who brings back a horse that died; TraversePos: where Link stands
        u, tp = o['UnitConfigName'], (o.get('!Parameters') or {}).get('TraversePos')
        return 'horse_gods', {'display_name': self.name(u) or u, 'actor': u, 'position': pos(tp or o['Translate'])}

    def _fairy(self, o):
        # the Great Fairy of fountain N (RevivalGreatFairyN+1 when restored)
        u = o['UnitConfigName']
        done = self._flag(f'RevivalGreatFairy{int(u.rsplit("_", 1)[1]) + 1}')
        entry = {'display_name': self.name(u) or 'Great Fairy', 'position': pos(o['Translate'])}
        return 'great_fairies', entry | {'completion_hash': done, 'actor': u}

    def _boss(self, o):
        # (the Champions' Ballad's Igneo Talus Titan and Molduking, Enemy_Golem_Fire_R / Enemy_SandwormR, are quest
        # bosses: their IsDefeat flag stays 0 even in a 100% save)
        u = o['UnitConfigName']
        done = None if u.endswith('R') else self._flag(f'MainField_IsDefeat_{u}_{o.get("HashId")}')
        if done is None:
            return None
        key = next(k for prefix, k in BOSSES if u.startswith(prefix))
        entry = {
            'display_name': self.name(u) or u,
            'completion_hash': done,
            'position': pos(o['Translate']),
            'actor': u,
        }
        return key, entry | (self._necklace(o) if key == 'hinoxes' else {})

    def _necklace(self, o):
        # a Hinox's necklace: the weapons it drops (EquipItem1-5; Default: an empty slot)
        p = o.get('!Parameters') or {}
        worn = [p.get(f'EquipItem{i}') for i in range(1, 6)]
        worn = [n for n in (self.name(w) for w in worn if w and w != 'Default') if n]
        return {'necklace': worn} if worn else {}

    def _lynel(self, o):
        u = o['UnitConfigName']
        return 'lynels', {'display_name': self.name(u) or 'Lynel', 'position': pos(o['Translate']), 'actor': u}

    def _chest(self, o):
        u, hid = o['UnitConfigName'], o.get('HashId')
        done = self._flag(f'MainField_{u}_{hid}')
        if done is None:
            return None
        drop = (o.get('!Parameters') or {}).get('DropActor') or ''
        entry = {'completion_hash': done, 'position': pos(o['Translate']), 'actor': u} | self._chest_notes(o, drop)
        return ('armor_chests' if drop.startswith('Armor_') else 'treasure_chests'), entry

    def _chest_notes(self, o, drop):
        notes = {'dlc': True} if o.get('HashId') in self.dlc else {}
        hint = chest_hint(o, self.links)
        if hint:
            notes['hint'] = hint
        return notes | ({'display_name': self.name(drop) or drop, 'drop': drop} if drop else {})
