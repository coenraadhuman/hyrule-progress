"""Breath of the Wild's dragons (Farosh, Dinraal, Naydra): placed as Enemy_Dragon_<kind>, parked under the map, and
flown along the rails named Dragon_<kind>_... (their routes, from where each rises). The parts they drop: each
dragon's AI program names its tables in the shared drop table (Actor/DropTable/Enemy_Dragon.bdrop). Not tracked:
they fly every day."""

import collections
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from ...core.rails import route
from ...core.spots import dist, pos
from . import droptables, gamefiles
from .mapsections import rail_points

DRAGON = re.compile(r'Enemy_Dragon_([A-Za-z]+)')
DRAGON_RAIL = 'Dragon_{}_'
SAME_POINT = 5  # m: where one piece of a route ends and the next starts
CELL = 64  # m: the grid the ground is looked up in
PARKED = -100  # m: below this, an actor is parked under the map (the dragons themselves)
ABOVE = 10  # m: how far above a spot the ground may be


def _strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from _strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from _strings(x)


def dragon_drops(rf, actor):
    """The items a dragon drops: the tables of its drop table its AI program names. [] when the files differ."""
    files = droptables.pack(rf, actor)
    try:
        ai = gamefiles.aamp(files[f'Actor/AIProgram/{actor}.baiprog'])
    except KeyError, ValueError:
        return []
    named = droptables.tables(files)
    found = (item for name in _strings(ai) for item in named.get(name, []))
    return list(dict.fromkeys(found))


def dragon_starts(routes):
    """Where a dragon's route begins: each piece's start that no other piece ends at. A route without one (Naydra
    circles Mount Lanayru) begins at its highest point, the spring on the top."""
    starts = [r[0] for r in routes if not any(dist(r[0], o[-1]) < SAME_POINT for o in routes if o is not r)]
    return starts or [max((p for r in routes for p in r), key=lambda p: p[1])]


def _cell(t):
    return int(t[0] // CELL), int(t[2] // CELL)


class Ground:
    """`ground(spot)`: the height of the ground under a spot, the nearest placed actor at or below it (a dragon
    rises from a lake under the cliffs around it), or the spot's own height when none is near."""

    def __init__(self, objs):
        self.grid = collections.defaultdict(list)
        for t in (o.get('Translate') for o in objs):
            if t is not None:
                self.grid[_cell(t)].append(t)

    def __call__(self, t):
        x, z = _cell(t)
        cells = (self.grid.get((x + dx, z + dz), ()) for dx in (-1, 0, 1) for dz in (-1, 0, 1))
        near = [q for cell in cells for q in cell if PARKED < q[1] <= t[1] + ABOVE]
        return min(near, key=lambda q: (q[0] - t[0]) ** 2 + (q[2] - t[2]) ** 2)[1] if near else t[1]


@dataclass(frozen=True)
class Dragons:
    """The map's dragons, one entry where each of its routes begins, the first with the routes drawn. `name`: an
    ActorNames; `near`: the name of the place nearest a spot."""

    rf: Any
    name: Callable
    near: Callable

    def entries(self, objs, rails):
        kinds = sorted({m.group(1) for o in objs for m in [DRAGON.fullmatch(o['UnitConfigName'])] if m})
        ground = Ground(objs)
        return [e for kind in kinds for e in self._dragon(kind, rails, ground)]

    def _dragon(self, kind, rails, ground):
        own = [r for r in rails.values() if str(r.get('UniqueName') or '').startswith(DRAGON_RAIL.format(kind))]
        routes = [[q['Translate'] for q in r['RailPoints']] for r in own if len(r.get('RailPoints') or ()) > 1]
        if not routes:
            return []  # (a dragon without a route of its own, like Naydra under Malice)
        actor = f'Enemy_Dragon_{kind}'
        drops = [d for d in (self.name(i) for i in dragon_drops(self.rf, actor)) if d]
        base = {'display_name': self.name(actor) or kind, 'actor': actor, 'kind': kind}
        out = [
            base | {'position': pos([t[0], ground(t), t[2]]), 'place': self.near(t), 'drops': drops}
            for t in dragon_starts(routes)
        ]
        out[0]['route'] = [route(points) for points in map(rail_points, own) if points]  # (drawn once per dragon)
        return out
