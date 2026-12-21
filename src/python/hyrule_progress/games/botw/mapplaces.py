"""Places from Breath of the Wild's location markers (Map/MainField/Static.smubin's LocationMarker and LocationPointer
lists): shrines, towers, Divine Beasts, villages, stables and Tech Labs; the named place nearest a spot; and the
map's own names for regions, lakes and mountains (Location.smubin)."""

import re
from collections.abc import Callable, Collection
from dataclasses import dataclass

from ...core.spots import pos
from . import gamefiles
from .gamefiles import crc

# Location marker icons that are a place you discover (shops sit inside towns and get no marker here)
PLACE_ICONS = {'Village', 'Hatago', 'CheckPoint', 'Labo', 'Castle', 'StartPoint', None}
# the Ancient Tech Labs (Hateno, Akkala) and the stables are their own categories
PLACE_KEYS = {'Labo': 'tech_labs', 'Hatago': 'stables'}
MARKER_KINDS = ('shrines', 'towers', 'divine_beasts', 'locations', 'tech_labs', 'stables')


def place_kind(m):
    """What sort of place a location is, for the zoom level its name shows from on the map (src/web/games/botw/game.ts
    PLACE_TIERS): the marker's icon (Village, Castle, Hatago = stable, Labo, CheckPoint, StartPoint; Kingdom = the one
    icon-less marker, "Hyrule Kingdom"), or for the plain name pointers 'Spot' (ShowLevel 4) / 'Detail' (8: the
    castle's rooms, small bridges), as the game shows them when zoomed in."""
    if 'ShowLevel' in m or 'PointerType' in m:
        return 'Detail' if (m.get('ShowLevel') or 0) > 4 else 'Spot'
    return m.get('Icon') or 'Kingdom'


def location_markers(static):
    return static.get('LocationMarker', []) + static.get('LocationPointer', [])


@dataclass(frozen=True)
class Markers:
    """The places the location markers stand for, each save flag once. `places`, `dungeons`: the names in
    StaticMsg/LocationMarker and StaticMsg/Dungeon; `seals`: a shrineseals.ShrineSeals; `dlc`: the save flags of the
    markers only the DLC adds."""

    places: dict
    dungeons: dict
    flags: Collection[str]
    seals: Callable
    dlc: frozenset = frozenset()

    def entries(self, static):
        data = {k: [] for k in MARKER_KINDS}
        seen = set()
        for m in location_markers(static):
            sf = m.get('SaveFlag')
            found = None if not sf or sf in seen or not m.get('MessageID') else self._entry(m, data['divine_beasts'])
            if found:
                seen.add(sf)
                data[found[0]].append(found[1])
        for kind in ('shrines', 'towers'):
            data[kind].sort(key=lambda o: o['internal_name'])
        return data

    def _flag(self, name):
        return crc(name) if name in self.flags else None

    def _name(self, mid):
        # the Champions' Ballad shrines (Dungeon120-135) have no LocationMarker text, only StaticMsg/Dungeon
        return self.places.get(mid) or self.dungeons.get(mid) or mid

    def _place(self, m):
        return {
            'internal_name': m['MessageID'],
            'display_name': self._name(m['MessageID']),
            'position': pos(m['Translate']),
        }

    def _entry(self, m, beasts):
        icon = m.get('Icon')
        if icon == 'Dungeon':
            return 'shrines', self._shrine(m)
        if icon == 'Tower':
            return 'towers', self._tower(m)
        if icon and icon.startswith('Remains'):
            return self._beast(m, beasts)
        return self._location(m)

    def _shrine(self, m):
        mid, sf = m['MessageID'], m['SaveFlag']
        o = self._place(m) | {'completion_hash': self._flag(f'Clear_{mid}'), 'found_hash': self._flag(sf)}
        if sf in self.dlc:
            o['dlc'] = True
        sub = self.dungeons.get(f'{mid}_sub')
        if sub:
            o['subtitle'] = sub
        return o | self._seal(m)

    def _seal(self, m):
        seal, quest = self.seals(m)
        if not seal:
            return {}
        return {'seal': seal} | ({'seal_quest': quest} if quest else {})

    def _tower(self, m):
        n = re.sub(r'\D', '', m['MessageID'])
        return self._place(m) | {'completion_hash': self._flag(f'MapTower_{int(n):02d}') if n else None}

    def _beast(self, m, beasts):
        # a Divine Beast marker moves with the beast; the location marker with Clear_ is the one that counts
        icon = m['Icon']
        if any(o['internal_name'] == icon for o in beasts):
            return None
        name = self.places.get(icon) or self._name(m['MessageID'])
        entry = {'internal_name': icon, 'display_name': name, 'position': pos(m['Translate'])}
        return 'divine_beasts', entry | {'completion_hash': self._flag(f'Clear_{icon}')}

    def _location(self, m):
        icon, sf = m.get('Icon'), m['SaveFlag']
        if icon not in PLACE_ICONS or not sf.startswith('Location_') or sf not in self.flags:
            return None
        return PLACE_KEYS.get(icon, 'locations'), self._place(m) | {'completion_hash': crc(sf), 'kind': place_kind(m)}


def nearest_place(static, places):
    """The name of the named place nearest a spot ([x, y, z]), or None: a town or spring, not a shrine or tower next
    to it (a Goddess Statue, a dragon's spring are named after it)."""
    named = [
        (m['Translate'], places[m['MessageID']])
        for m in location_markers(static)
        if places.get(m.get('MessageID') or '') and m.get('Icon') not in ('Dungeon', 'Tower')
    ]

    def nearest(t):
        return min(named, key=lambda p: (p[0]['X'] - t[0]) ** 2 + (p[0]['Z'] - t[2]) ** 2)[1] if named else None

    return nearest


# The game map's own names for regions, lakes, mountains and forests (Map/MainField/Location.smubin): MessageID (its
# text is in StaticMsg/LocationMarker), ShowLevel (the map zoom it shows at: 1 the whole map ... 8 close up) and Type
# (0 water, 3 lava, 4 forest, 5 land, 6 region, 7 mountain). The game repeats a name along a long river or meadow:
# one within NAME_REPEAT metres of the same name is left out.
NAME_REPEAT = 700
NAME_KINDS = {0: 'water', 3: 'lava', 4: 'forest', 5: 'land', 6: 'region', 7: 'mountain'}


def region_names(rf, places):
    try:
        doc = gamefiles.byml(rf.pack('Pack/Bootup.pack', dlc=False)['Map/MainField/Location.smubin'])
    except KeyError:
        return []
    out, seen = [], {}
    for m in doc:
        name = places.get(m.get('MessageID') or '')
        if not name or 'Translate' not in m:
            continue
        p = pos(m['Translate'])
        if any(abs(p['x'] - q['x']) + abs(p['z'] - q['z']) < NAME_REPEAT for q in seen.get(name, ())):
            continue
        seen.setdefault(name, []).append(p)
        out.append(
            {'name': name, 'level': m.get('ShowLevel', 4), 'kind': NAME_KINDS.get(m.get('Type'), 'land'), 'position': p}
        )
    return out
