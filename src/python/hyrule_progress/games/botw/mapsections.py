"""Breath of the Wild's map as placed in its files: the location markers and Korok list of Map/MainField/Static.smubin,
the actors and rails placed in the 80 map sections (Map/MainField/<A-J>-<1-8>_Static and _Dynamic), and which of
those actors' signals lead to which (LinksToObj, through the logic tags)."""

import re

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


def placed_actors(rf, log=print, rails=None):
    """Every actor placed in the 80 MainField sections, read once per build. The DLC's copies of a section win over
    the base game's. Pass a dict as `rails` to also get the sections' rails by HashId (the paths moving things
    follow)."""
    objs, found = rf.memo('placed actors', lambda: _read_sections(rf, log))
    if rails is not None:
        rails.update(found)
    return objs


def _read_sections(rf, log):
    titlebg = rf.pack('Pack/TitleBG.pack', dlc=False)
    aoc = rf.pack('Pack/AocMainField.pack') if rf.exists('Pack/AocMainField.pack') else {}
    objs, rails = [], {}
    for sec in SECTIONS:
        for kind in SECTION_KINDS:
            data = _section(rf, f'Map/MainField/{sec}/{sec}_{kind}.smubin', titlebg, aoc)
            doc = gamefiles.byml(data) if data else {}
            objs.extend(doc.get('Objs', []))
            for rail in doc.get('Rails') or ():
                rails.setdefault(rail.get('HashId'), rail)
        if sec.endswith('8'):
            log(f'map data: section {sec[0]} read')
    return objs, rails


def _section(rf, rel, titlebg, aoc):
    """A section file: the DLC's own copy, else the one in the DLC's or the base game's pack, else the loose one."""
    if rf.aoc and rf.path(rel) and rf.path(rel) != rf.base / rel:
        return rf.read(rel)
    for pack in (aoc, titlebg):
        if rel in pack:
            return pack[rel]
    return rf.read(rel, dlc=False) if rf.exists(rel) else None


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
