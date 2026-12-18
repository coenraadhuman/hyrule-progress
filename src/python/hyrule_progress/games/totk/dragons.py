"""Tears of the Kingdom's dragons, from the placed actors: the routes each flies (its rails named *Rail_For_Dragon_*;
the last battle's spiral is not one), and the parts it drops (the item actors its ActorHolderParam holds). Each is
shown where its first route starts, above where the game keeps it, and on the surface map: its routes dive into the
Depths or climb to the sky islands, over the same land."""

import re

from ...core.rails import along, route
from ...core.spots import pos
from . import gamefiles
from .gamefiles import basename

DRAGON = re.compile(r'Enemy_Dragon_([A-Za-z]+)')
DRAGON_RAIL = re.compile(r'(^|_)Rail_For_Dragon_')
SHOWN_ON = 'surface'  # the page's layer (game.ts layers) the dragons are shown on
HOLDER = 'Component/ActorHolderParam/{}.game__component__ActorHolderParam.bgyml'


class Dragons:
    """`rails` of every placement file and `note` every dragon while reading; `found` then gives map_data's
    dragons."""

    def __init__(self):
        self.routes = {}  # rail hash -> the dragon route
        self.placed = {}  # dragon hash -> (actor, [its rails' hashes])

    def rails(self, doc):
        for rail in doc.get('Rails') or []:
            if DRAGON_RAIL.search((rail.get('Dynamic') or {}).get('UniqueName') or ''):
                self.routes[rail.get('Hash')] = rail

    def note(self, actor, h, _t, a):
        """A placed dragon (Placement's noter: actor name, hash, where, the placement)."""
        self.placed[h] = (actor, [ref.get('Dst') for ref in a.get('Rails') or []])

    def found(self, rf, game):
        out = []
        for actor, refs in self.placed.values():
            lines = [line for line in (_line(self.routes[h]) for h in refs if h in self.routes) if line]
            if lines:
                out.append(
                    _dragon(actor, lines, game) | {'drops': drops(rf, game, actor), 'route': list(map(route, lines))}
                )
        return out


def _line(rail):
    """Points along a dragon's rail: each point's Control0 and Control1 are in the world (towards the previous point
    and the next)."""
    points = [(p['Translate'], p.get('Control0'), p.get('Control1')) for p in rail.get('Points') or []]
    return along(points, rail.get('IsClosed'))


def _dragon(actor, lines, game):
    kind = DRAGON.match(actor)
    return {
        'display_name': game.creature_name(actor) or actor,
        'actor': actor,
        'kind': kind.group(1) if kind else '',
        'position': pos(lines[0][0]),
        'layer': SHOWN_ON,
    }


def drops(rf, game, actor):
    """The parts a dragon drops when one is shot: the items among the actors it holds. [] when the files differ."""
    try:
        held = gamefiles.byml(gamefiles.sarc(rf.read(f'Pack/Actor/{actor}.pack.zs'))[HOLDER.format(actor)])
    except KeyError:
        return []
    names = (game.item_name(basename(s.get('Actor', ''))) for s in (held.get('ActorHoldSettings') or {}).values())
    return list(dict.fromkeys(name for name in names if name))
