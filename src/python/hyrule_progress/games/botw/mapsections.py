"""Breath of the Wild's map as placed in its files: the location markers and Korok list of Map/MainField/Static.smubin,
the actors and rails placed in the 80 map sections (Map/MainField/<A-J>-<1-8>_Static and _Dynamic), and which of
those actors' signals lead to which (LinksToObj, through the logic tags)."""

import re
from dataclasses import dataclass

from ...core.bymlfields import field_of_each
from ...core.rails import STEPS, along
from ...core.spots import pos
from . import gamefiles

SECTIONS = [f'{c}-{r}' for c in 'ABCDEFGHIJ' for r in range(1, 9)]
SECTION_KINDS = ('Static', 'Dynamic')
LOGIC = ('LinkTag', 'SwitchTimeLag', 'ActorObserver')  # the tags signals pass through on their way


def static_doc(rf):
    """Map/MainField/Static.smubin: the DLC's copy when installed (it adds the DLC shrines), else the base."""
    if rf.exists('Map/MainField/Static.smubin'):
        return gamefiles.byml(rf.read('Map/MainField/Static.smubin'))
    return gamefiles.byml(rf.pack('Pack/Bootup.pack', dlc=False)['Map/MainField/Static.smubin'])


@dataclass(frozen=True)
class DlcAdds:
    """What only the DLC puts on the map: placed actors by HashId, location markers (its shrines) by save flag."""

    actors: frozenset = frozenset()
    markers: frozenset = frozenset()


def dlc_adds(rf, static, objs):
    """What `static` and `objs`, read with the DLC on top, have that the base game's own copies don't, Master Mode's
    actors left out (the DLC brings them too, for Master Mode only). Nothing without the DLC."""
    if not rf.aoc:
        return DlcAdds()
    hard = _hashes(o for o in objs if (o.get('!Parameters') or {}).get('IsHardModeActor'))
    markers = _save_flags(static) - _save_flags(static_doc(rf.without_dlc()))
    return DlcAdds(frozenset(_new_actors(rf) - hard), frozenset(markers))


def _new_actors(rf):
    """The actors of the sections the DLC brings its own copy of that the base game's copy hasn't (of the base copies
    only the HashIds are read: reading all of them would add half a minute to the build)."""
    base_files = _SectionFiles(rf.without_dlc())
    dlc_sections = rf.memo('placed actors', lambda: _read_sections(rf, print))[2]
    return set().union(*(have - _section_hashes(base_files(rel)) for rel, have in dlc_sections.items()))


def _section_hashes(data):
    return set(field_of_each(data, 'Objs', 'HashId')) if data else set()


def _hashes(objs):
    return {o.get('HashId') for o in objs}


def _save_flags(static):
    return {m.get('SaveFlag') for m in static.get('LocationMarker', [])}


def placed_actors(rf, log=print, rails=None):
    """Every actor placed in the 80 MainField sections, read once per build. The DLC's copies of a section win over
    the base game's. Pass a dict as `rails` to also get the sections' rails by HashId (the paths moving things
    follow)."""
    objs, found, _ids = rf.memo('placed actors', lambda: _read_sections(rf, log))
    if rails is not None:
        rails.update(found)
    return objs


def _read_sections(rf, log):
    """The placed actors, the rails by HashId, and the HashIds of the actors of each section the DLC brings."""
    files = _SectionFiles(rf)
    objs, rails, ids = [], {}, {}
    for rel in _section_files(log):
        doc = gamefiles.byml(data) if (data := files(rel)) else {}
        objs.extend(doc.get('Objs', []))
        if files.from_dlc(rel):
            ids[rel] = _hashes(doc.get('Objs', []))
        for rail in doc.get('Rails') or ():
            rails.setdefault(rail.get('HashId'), rail)
    return objs, rails, ids


def _section_files(log):
    for sec in SECTIONS:
        for kind in SECTION_KINDS:
            yield f'Map/MainField/{sec}/{sec}_{kind}.smubin'
        if sec.endswith('8'):
            log(f'map data: section {sec[0]} read')


class _SectionFiles:
    """A section file: the DLC's own copy, else the one in the DLC's or the base game's pack, else the loose one."""

    def __init__(self, rf):
        self.rf = rf
        self.titlebg = rf.pack('Pack/TitleBG.pack', dlc=False)
        self.aoc = rf.pack('Pack/AocMainField.pack') if rf.exists('Pack/AocMainField.pack') else {}

    def from_dlc(self, rel):
        return self._own_dlc_copy(rel) or rel in self.aoc

    def _own_dlc_copy(self, rel):
        path = self.rf.path(rel)
        return bool(self.rf.aoc and path and path != self.rf.base / rel)

    def __call__(self, rel):
        if self._own_dlc_copy(rel):
            return self.rf.read(rel)
        for pack in (self.aoc, self.titlebg):
            if rel in pack:
                return pack[rel]
        return self.rf.read(rel, dlc=False) if self.rf.exists(rel) else None


def base(name):
    """An actor's name without the number of its copy (Obj_Plant_Korok_A_01 -> Obj_Plant_Korok_A)."""
    return re.sub(r'_\d+$', '', name or '')


def rail_points(rail, per=STEPS):
    """Points along a placed rail, as positions (core.rails.along): each point's two ControlPoints, on a Bezier rail,
    are relative to it ([0] towards the previous point, [1] towards the next). None for a rail of fewer than two
    points."""
    bezier = rail.get('RailType') == 'Bezier'
    line = along([_rail_point(p, bezier) for p in rail.get('RailPoints') or []], rail.get('IsClosed'), per)
    return line and [pos(q) for q in line]


def _rail_point(p, bezier):
    t, controls = p['Translate'], p.get('ControlPoints') if bezier else None
    if not controls:
        return t, None, None
    arriving, leaving = ([t[j] + c[j] for j in range(3)] for c in controls)
    return t, arriving, leaving


class Links:
    """Who links to what among the placed actors: `by_hash` (HashId -> actor), `into` (HashId -> [(actor linking to
    it, link name)])."""

    def __init__(self, objs):
        self.by_hash, self.into = {}, {}
        for o in objs:
            self.by_hash.setdefault(o.get('HashId'), o)
            for link in o.get('LinksToObj') or ():
                self.into.setdefault(link.get('DestUnitHashId'), []).append((o, link.get('DefinitionName')))

    def sources(self, h):
        """The actors whose signals lead to `h` through the logic tags (not a Korok's own respawn link,
        CopyWaitRevival), and the actor names the ActorObserverTags along the way watch."""
        actors, watched, todo, seen = [], set(), [h], {h}
        while todo:
            for o, link in self.into.get(todo.pop(), ()):
                if link == 'CopyWaitRevival' or o['HashId'] in seen:
                    continue
                seen.add(o['HashId'])
                if not o['UnitConfigName'].startswith(LOGIC):
                    actors.append(o)
                    continue
                if o['UnitConfigName'] == 'ActorObserverTag':
                    watched.add(base((o.get('!Parameters') or {}).get('ActorName')))
                todo.append(o['HashId'])
        return actors, watched
