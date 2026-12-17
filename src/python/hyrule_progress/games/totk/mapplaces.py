"""Places from Tears of the Kingdom's location index (Banc/<Field>/LocationArea): shrines, lightroots, caves (and
their Bubbul frogs), wells, chasms, Skyview Towers, the Dragon Tears' geoglyphs and named places; and the device
dispensers (Banc/<Field>/RecycleBox)."""

import re

from ...core.spots import dist, pos, xyz
from . import gamefiles
from .gamefiles import basename
from .gamehash import mmh3

FIELDS = ('MainField', 'MinusField')
# category -> (map_data.json key, the flag's prefix): done when the flag is set
FLAGGED = {
    'Shrine': ('shrines', 'DungeonState'),
    'CheckPoint': ('lightroots', 'ArrivalPointState'),
    'Tower': ('skyview_towers', 'IsOpenCannon'),  # activated: its launch pad (cannon) is open
}
CAVES = {'CaveEntranceNormal': 'caves', 'CaveEntranceSpecial': 'chasms', 'CaveEntranceWell': 'wells'}
# LocationArea categories shown as named places (the ones discovered by visiting); shops, districts, small spots and
# towers are left out. Stables and the Ancient Tech Labs (whatever their category: HatenoLabo, AncientLabo) are
# layers of their own, as in Breath of the Wild.
PLACE_CATEGORIES = re.compile(r'^(City|Dungeon|SkyArchipelago|SpotBig.*|SpotMiddle\w+)$')
STABLES = 'Stable'
TECH_LAB = re.compile(r'Labo$')


def place_name(data, t):
    """The name of the place nearest to `t` (towns, stables, labs, ...; not the Device Dispensers, which all have the
    same name). By the distance in all three directions: the Sky, Surface and Depths are one above the other."""
    named = [o for k in ('locations', 'stables', 'tech_labs') for o in data[k] if o.get('kind') != 'Dispenser']
    best = min(named, key=lambda o: dist(xyz(o['position']), t), default=None)
    return best and best['display_name']


def spot(name, display, flag, at):
    """A map object with a name and a completion flag."""
    return {'internal_name': name, 'display_name': display, 'completion_hash': flag, 'position': pos(at)}


class LocationIndex:
    """Adds the location index's places to `data` (map_data.json's lists), named by `names` (the place names)."""

    def __init__(self, data, names):
        self.data, self.names = data, names
        self.spots = {}  # every place: name -> its first spot
        self.tear_areas = {}  # Dragon Tear geoglyph: name -> (display name, spot)

    def read(self, rf, field):
        area = gamefiles.byml(rf.read(f'Banc/{field}/LocationArea/{field}.locationarea.byml.zs')) or {}
        for cat, entries in area.items():
            for entry in (e for e in entries or [] if e.get('Trans')):
                self._add(cat, basename(entry['LocationName']), entry)
        boxes = gamefiles.byml(rf.read(f'Banc/{field}/RecycleBox/{field}.recyclebox.byml.zs')) or {}
        self.data['locations'] += [self._dispenser(iid, box) for iid, box in boxes.items()]

    def _add(self, cat, name, entry):
        self.spots[name] = entry['Trans'][0]
        add = self._lab if TECH_LAB.search(name) else self._adder(cat)
        if add:
            add(cat, name, entry)

    def _adder(self, cat):
        if cat == STABLES:
            return self._stable
        if cat in FLAGGED:
            return self._flagged
        if cat in CAVES:
            return self._cave
        if cat == 'DragonTears':
            return self._tear
        return self._place if PLACE_CATEGORIES.match(cat) else None

    def _display(self, name):
        return self.names.get(name, name)

    def _flagged(self, cat, name, entry):
        key, prefix = FLAGGED[cat]
        self.data[key].append(spot(name, self._display(name), mmh3(f'{prefix}.{name}'), entry['Trans'][0]))

    def _cave(self, cat, name, entry):
        """One marker per entrance; a DeepHole cave is a chasm. A cave with a map marker for its Bubbul frog: the
        frog's medal, once."""
        key = 'chasms' if CAVES[cat] == 'caves' and name.startswith('DeepHole') else CAVES[cat]
        flag = mmh3(f'IsVisitLocation.{name}')
        self.data[key] += [spot(name, self._display(name), flag, t) for t in entry['Trans']]
        markers = entry.get('CaveMarkerInfo') or []
        if markers and not any(b['internal_name'] == name for b in self.data['bubbuls']):
            medal = mmh3(f'IsGetCaveMasterMedal.{name}')
            self.data['bubbuls'].append(spot(name, self._display(name), medal, markers[0]['Trans']))

    def _tear(self, _cat, name, entry):
        """The geoglyph; the tear's exact spot comes from its actor (see landmarks)."""
        if name[-2:].isdigit():
            display = self.names.get(name) or f"Dragon's Tear {int(name[-2:])}"
        else:
            display = self._display(name)
        self.tear_areas[name] = (display, entry['Trans'][0])

    def _place(self, cat, name, entry):
        self.data['locations'].append(self._visited(cat, name, entry))

    def _stable(self, cat, name, entry):
        self.data['stables'].append(self._visited(cat, name, entry))

    def _lab(self, cat, name, entry):
        self.data['tech_labs'].append(self._visited(cat, name, entry))

    def _visited(self, cat, name, entry):
        """A place done once visited. kind: the LocationArea category, for the zoom its name shows from
        (src/web/games/totk/game.ts)."""
        return {
            'display_name': self._display(name),
            'completion_hash': mmh3(f'IsVisitLocation.{name}'),
            'position': pos(entry['Trans'][0]),
            'kind': cat,
        }

    @staticmethod
    def _dispenser(iid, box):
        """Device dispensers count as places on the map too."""
        return {
            'display_name': 'Device Dispenser',
            'completion_hash': mmh3(f'RecycleBoxData.{iid}.IsVisit'),
            'position': pos(box['Trans']),
            'kind': 'Dispenser',
        }
