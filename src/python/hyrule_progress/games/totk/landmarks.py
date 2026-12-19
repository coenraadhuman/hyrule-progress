"""Tears of the Kingdom's map objects found by their placed actors and kept when the game has a flag for them: Bubbul
frogs where their cave has no map marker, places with only a map label, the Dragon Tears and the Great Fairies; and
the schema stones, where the Steward Construct or quest that hands each out is (core.eventflows)."""

import re

from ...core.eventflows import HandOut, by_item, handed_out
from ...core.spots import nearest, pos
from .build_quests import start
from .gamefiles import basename
from .gamehash import mmh3
from .mapplaces import spot

# Places that have no LocationArea entry but a map label (LocationMarker actor) and a visit flag: Bargainer Statues,
# Forge Constructs and the Smithing Construct.
MARKER_PLACES = re.compile(r'^(DemonStatue_\d+|SmallDemonStatue|SmeltShopGolem_\d+|ForgeShopGolem)$')
TEAR_NEAR = 600  # the tear actor inside its geoglyph
# the schema stones, not the Yiga schematics (Obj_AutoBuilderDraftAssassin_NN)
SCHEMA_STONES = HandOut(('ActorName', 'Draft_Actor'), 'Obj_AutoBuilderDraft_')
FLOWS = ('Event/EventFlow/', '.bfevfl.zs')  # (some in more than one version: <name>.<version>.bfevfl.zs)


class Landmarks:
    """What the placement data says of them (by spot), added to `data` (map_data.json's lists) at the end."""

    def __init__(self, data, game):
        self.data, self.game = data, game
        self.frogs, self.markers, self.fairies = {}, {}, {}  # cave / place / fairy actor -> first spot
        self.tears = []

    def add(self, tear_areas):
        self._bubbuls()
        self._markers()
        self._tears(tear_areas)
        self._fairies()

    def _flagged(self, found, flag_name):
        """(name, spot, flag) of what was found, for the ones the game has a flag for."""
        for name, t in sorted(found.items()):
            flag = mmh3(flag_name(name))
            if flag in self.game.flags:
                yield name, t, flag

    def _bubbuls(self):
        """Bubbul frogs in places without a cave map marker (the Ancient Zora Waterworks): at the frog itself."""
        known = {o['internal_name'] for o in self.data['bubbuls']}
        for loc, t, flag in self._flagged(self.frogs, lambda loc: f'IsGetCaveMasterMedal.{loc}'):
            if loc and loc not in known:
                self.data['bubbuls'].append(spot(loc, self.game.place(loc), flag, t))

    def _markers(self):
        shown = {o['completion_hash'] for o in self.data['locations']}
        for loc, t, flag in self._flagged(self.markers, lambda loc: f'IsVisitLocation.{loc}'):
            if flag not in shown:
                place = {'display_name': self.game.place(loc), 'completion_hash': flag, 'position': pos(t)}
                self.data['locations'].append({**place, 'kind': 'Marker'})

    def _tears(self, tear_areas):
        """The tear actor inside each geoglyph (memory watched = Complete_DragonTearsNN)."""
        areas = {name: t for name, (_, t) in tear_areas.items()}
        for name, t, flag in self._flagged(areas, lambda name: f'Complete_{name}'):
            at = nearest(self.tears, t, TEAR_NEAR) or t
            self.data['dragon_tears'].append(spot(name, tear_areas[name][0], flag, at))

    def _fairies(self):
        """Revived = IsAppear_DressFairy_NN; at the fairy's fountain."""
        for g, t, flag in self._flagged(self.fairies, lambda g: f'IsAppear_{g[4:]}'):
            name = self.game.npcs.get(f'{g}_Name', 'Great Fairy')
            self.data['great_fairies'].append({'display_name': name, 'completion_hash': flag, 'position': pos(t)})


def schema_givers(rf):
    """{schema stone: [names of the event flows that hand it out]}."""
    return by_item(handed_out(((basename(p), rf.read(p)) for p in rf.find(*FLOWS)), SCHEMA_STONES))


class Givers:
    """Where the one an event flow is named after is: the character where they stand (`placed`: {actor: [spots]}),
    or the quest (`quests`: the quest table's rows by id) where it starts."""

    def __init__(self, placed, quests):
        self.placed, self.quests = placed, quests

    def spot(self, flow):
        if flow in self.placed:
            return self.placed[flow][0]
        row = self.quests.get(flow)
        return next(iter(start(row, [])['points']), None) if row else None


def schema_stones(game, givers, where):
    """The schema stones (`givers`: schema_givers), where the first of their flows that `where` finds is."""
    found = ((draft, next(filter(None, map(where, flows)), None)) for draft, flows in givers.items())
    return [
        {
            'completion_hash': mmh3(f'ReadyMadeAutoBuilderDraft.{draft}.IsOwned'),
            'display_name': game.drafts.get(f'{draft}_Name', draft),
            'position': pos(at),
        }
        for draft, at in found
        if at
    ]
