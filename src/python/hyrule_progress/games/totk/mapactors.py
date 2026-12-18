"""Tears of the Kingdom's placed actors (Banc/<Field>/<section>_Static|Dynamic, Sky, Cave, DeepHole, ...): bosses and
Lynels, treasure chests by what's inside (Sage's Wills, old maps, Yiga schematics, armor, the rest) and Addison's
signboards; and on the way, the Korok puzzles' pieces, the landmarks' actors and where the shopkeepers stand."""

import re

from ...core.services import Service
from ...core.spots import pos
from . import gamefiles
from .bosses import BOSSES, details
from .chesthints import ChestHints
from .dragons import Dragons
from .gamehash import mmh3
from .koroks import KOROK_ACTORS, Puzzles
from .landmarks import MARKER_PLACES, Landmarks

PLACEMENT = re.compile(
    r'Banc/(MainField|MinusField)/'
    r'([A-J]-\d_(Static|Dynamic)|Sky/.*|Cave/.*|DeepHole/.*|LargeDungeon/.*|Castle/.*)\.bcett\.byml\.zs$'
)
SHOP_ACTORS = ('Npc_', 'TwnObj_DemonStatue', 'FldObj_AmosStatue')  # who may sell armor
SIGNPOST = 'Npc_CraftSignboard001'
FAIRY = re.compile(r'Npc_DressFairy_\d\d$')
HORSE_GOD = re.compile(r'HorseGod\d+$')  # Malanya (not HorseGodTextNPC, the stables' signs that tell of her)
# Places to use (core.services): every Goddess Statue variant, and the cooking pots whether they start lit
# (Item_CookSetOnFire) or not; a pan without its pot (_PanOnly) is left out, as in Breath of the Wild.
SERVICES = (
    Service(r'TwnObj_GoddesStatue_.*', 'goddess_statues', same=15, named=True),
    Service(r'Item_CookSet(OnFire)?(_C)?', 'cooking_pots', same=2),
)
SERVICE_ACTORS = re.compile('|'.join(f'(?:{s.pattern})' for s in SERVICES))
# puzzle pieces and landmarks kept by where they are: actor -> (Placement attribute, its list)
SPOTS = {
    'FldObj_KorokStartingBlock_A_01': ('puzzles', 'start_blocks'),
    'FldObj_KorokGoalBlock_A_02': ('puzzles', 'landing_blocks'),
    'Obj_KorokPotFixedVine_A_01': ('puzzles', 'vine_pots'),
    'FldObj_DragonTears_01': ('landmarks', 'tears'),
}


def _dynamic(actor):
    return actor.get('Dynamic') or {}


class Placement:
    """Every placed actor, once (by its Hash). Adds what the map shows to `data` (map_data.json's lists)."""

    def __init__(self, data, game):
        self.data, self.game = data, game
        self.seen = set()
        self.puzzles, self.landmarks = Puzzles(), Landmarks(data, game)
        self.shops = {}  # actor -> where it stands
        self.services = []  # (actor, where it stands) of the Goddess Statues and cooking pots
        self.chest_hints = ChestHints()
        self.dragons = Dragons()

    def read(self, rf):
        for path in filter(PLACEMENT.match, rf.find('Banc/')):
            doc = gamefiles.byml(rf.read(path)) or {}
            self.dragons.rails(doc)
            for actor in doc.get('Actors') or []:
                self.add(actor)
        self.chest_hints.apply()

    def add(self, a):
        self.chest_hints.note(a)
        g, h, t = a.get('Gyaml') or '', a.get('Hash'), a.get('Translate')
        if not h or not t or h in self.seen:
            return
        if g.startswith(SHOP_ACTORS):
            self.shops.setdefault(g, []).append(t)
        if SERVICE_ACTORS.fullmatch(g):
            self.services.append((g, t))
        if g in SPOTS:
            owner, found = SPOTS[g]
            getattr(getattr(self, owner), found).append(t)
        note = self._noter(g)
        if note:
            note(g, h, t, a)
        show = self._shower(g)
        if show and show(g, h, t, a):
            self.seen.add(h)

    # ---- what the rest of the map data needs to know of an actor
    def _noter(self, g):
        if g in KOROK_ACTORS:
            return self._korok
        if g in NOTED:
            return getattr(self, NOTED[g])
        if g.startswith('Enemy_CaveMaster'):
            return self._frog
        if g.startswith('Enemy_Dragon_'):
            return self.dragons.note
        return self._fairy if FAIRY.match(g) else None

    def _korok(self, g, h, _t, a):
        self.puzzles.korok_kind[h] = (g, _dynamic(a).get('HideType'))

    def _flower(self, _g, _h, t, a):
        self.puzzles.flowers.append((t, _dynamic(a).get('TrackingFlowerType')))

    def _carry(self, g, h, t, a):
        self.puzzles.carry[h] = (g, t, [link.get('Dst') for link in a.get('Links') or []])

    def _frog(self, _g, _h, t, a):
        """A Bubbul frog; LocationName = its cave."""
        self.landmarks.frogs.setdefault(_dynamic(a).get('LocationName', ''), t)

    def _marker(self, _g, _h, t, a):
        loc = _dynamic(a).get('Location', '')
        if MARKER_PLACES.match(loc):
            self.landmarks.markers.setdefault(loc, t)

    def _fairy(self, g, _h, t, _a):
        self.landmarks.fairies.setdefault(g, t)

    # ---- what the map shows of an actor; True when shown
    def _shower(self, g):
        if g.startswith('Enemy_Lynel'):
            return self._lynel
        if g.startswith('Enemy_'):
            return self._boss
        if g == SIGNPOST:
            return self._signpost
        if HORSE_GOD.match(g):
            return self._horse_god
        return self._chest if g.startswith('TBox_') else None

    def _lynel(self, g, _h, t, _a):
        """Lynels come back with every Blood Moon and their defeat flag resets with them, so only where they are."""
        name = self.game.creatures.get(g.replace('_Boss', '') + '_Name') or 'Lynel'
        self.data['lynels'].append({'display_name': name, 'position': pos(t), 'actor': g})
        return True

    def _boss(self, g, h, t, a):
        kind, flag = g.split('_')[1], mmh3(f'IsDefeatBossEnemy.{h}')
        if kind not in BOSSES or flag not in self.game.flags:
            return False
        boss = {'completion_hash': flag, 'position': pos(t), 'actor': g}
        self.data[BOSSES[kind]].append(boss | details(self.game, g, _dynamic(a)))
        return True

    def _horse_god(self, g, _h, t, _a):
        """Malanya, who brings back a horse that died: a place to go, nothing to complete."""
        self.data['horse_gods'].append(
            {'display_name': self.game.npcs.get(f'{g}_Name') or g, 'actor': g, 'position': pos(t)}
        )
        return True

    def _signpost(self, _g, h, t, _a):
        self.data['addison_signposts'].append({'guid_hash': str(h), 'position': pos(t)})
        return True

    def _chest(self, g, h, t, a):
        """Opened chests are in the save's GUID list."""
        key, chest = self._chest_by_content(_dynamic(a).get('Drop__DropActor', ''), h, t)
        self.data[key].append(chest)
        self.chest_hints.chest(h, g, chest)
        return True

    def _chest_by_content(self, drop, h, t):
        if drop == 'Obj_SageWill':
            return 'sages_wills', {'guid_hash': str(h), 'position': pos(t)}
        if drop in self.game.treasure_maps:
            flag = mmh3(f'IsFindTreasureMap.{self.game.treasure_maps[drop]}')
            return 'old_maps', {'completion_hash': flag, 'position': pos(t), 'display_name': f'Old map ({drop[-2:]})'}
        if drop.startswith('Obj_AutoBuilderDraftAssassin_'):
            flag = mmh3(f'ReadyMadeAutoBuilderDraft.{drop}.IsOwned')
            name = self.game.drafts.get(f'{drop}_Name', drop)
            return 'yiga_schematics', {'completion_hash': flag, 'display_name': name, 'position': pos(t)}
        name = self.game.item_name(drop)
        if drop.startswith('Armor_'):
            return 'armor_chests', {
                'guid_hash': str(h),
                'position': pos(t),
                'drop': drop,
                'display_name': name or 'Armor',
            }
        return 'treasure_chests', {'guid_hash': str(h), 'position': pos(t), 'display_name': name or 'Treasure chest'}


NOTED = {
    'Obj_Plant_Korok_A_01': '_flower',
    'KorokCarry_Destination': '_carry',
    'KorokCarryPassenger_Pair': '_carry',
    'LocationMarker': '_marker',
}
