"""Tears of the Kingdom's map objects found by their placed actors and kept when the game has a flag for them: Bubbul
frogs where their cave has no map marker, places with only a map label, the Dragon Tears and the Great Fairies; and
the schema stones, at the places that hand them out."""

import re

from ...core.spots import nearest, pos
from .gamehash import mmh3
from .mapplaces import spot

# Places that have no LocationArea entry but a map label (LocationMarker actor) and a visit flag: Bargainer Statues,
# Forge Constructs and the Smithing Construct.
MARKER_PLACES = re.compile(r'^(DemonStatue_\d+|SmallDemonStatue|SmeltShopGolem_\d+|ForgeShopGolem)$')
TEAR_NEAR = 600  # the tear actor inside its geoglyph
# The 12 schema stones are handed out by event scripts, not stored in an index: which place gives which.
SCHEMA_SITES = {
    'Obj_AutoBuilderDraft_00': 'SmeltShopGolem_10',
    'Obj_AutoBuilderDraft_01': 'MinusField_Rito',
    'Obj_AutoBuilderDraft_02': 'SmeltShopGolem_01',
    'Obj_AutoBuilderDraft_03': 'SmeltShopGolem_03',
    'Obj_AutoBuilderDraft_04': 'MinusField_Hateno',
    'Obj_AutoBuilderDraft_05': 'SmeltShopGolem_09',
    'Obj_AutoBuilderDraft_06': 'SmeltShopGolem_06',
    'Obj_AutoBuilderDraft_07': 'SmeltShopGolem_02',
    'Obj_AutoBuilderDraft_08': 'SmeltShopGolem_07',
    'Obj_AutoBuilderDraft_09': 'MinusField_Goron',
    'Obj_AutoBuilderDraft_10': 'MinusField_StartPoint',
    'Obj_AutoBuilderDraft_11': 'MinusField_StartPoint',
}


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


def schema_stones(game, spots):
    """The schema stones, at the place (`spots`: from the location index) that gives each."""
    return [
        {
            'completion_hash': mmh3(f'ReadyMadeAutoBuilderDraft.{draft}.IsOwned'),
            'display_name': game.drafts.get(f'{draft}_Name', draft),
            'position': pos(spots[site]),
        }
        for draft, site in SCHEMA_SITES.items()
        if site in spots
    ]
