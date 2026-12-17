"""Tears of the Kingdom's Korok seeds and Korok friends (Banc/MainField/HiddenKorok, by instance ID): the puzzle by
the Korok actor's HideType, and its route from the puzzle's pieces nearby (trail flowers, race start blocks, landing
targets, Korok friends' pairs)."""

from functools import cached_property

from ...core.spots import dist, nearest, pos
from .gamehash import mmh3

KOROK_ACTORS = ('Npc_HiddenKorokFly', 'Npc_HiddenKorokGround')
# Korok puzzle by the Korok actor's Dynamic.HideType (no HideType: a Korok under a liftable rock).
# 10 is both acorn puzzles: with a vine-held pot nearby it's the acorn in a hole.
HIDE_TYPES = {
    None: 'Lift the rock',
    1: 'Glowing light',
    2: 'Dive through the light',
    3: 'Flower trail',
    4: 'Race to the goal',
    5: 'Moving light',
    6: 'Complete the rock pattern',
    7: 'Offering plate',
    8: 'Pinwheel balloons',
    9: 'Shoot the balloon',
    10: 'Hanging acorn',
    11: 'Land on the target',
    12: 'Provide shelter',
    13: 'Repair the roof',
    15: 'Block puzzle',
    17: 'Catch the light',
    18: 'Touch the target',
    19: 'Catch the seed',
    20: 'Pull the plug',
    23: 'Through the roof',
    24: 'Boulder stand',
    25: 'Ring the bell',
}
ACORN, TRAIL, RACE, GLIDE = 10, 3, 4, 11
POT_NEAR = 30  # a vine-held pot this close: the acorn goes in a hole
FLOWER_LINK = 60  # trail flowers closer than this to each other are one trail
PAIR_NEAR = 5  # Korok friends' destination this close to where the pair is taken


class Puzzles:
    """The Korok puzzles' pieces found in the placement data."""

    def __init__(self):
        self.korok_kind = {}  # Korok actor Hash -> (actor, HideType)
        self.flowers = []  # (position, TrackingFlowerType)
        self.start_blocks, self.landing_blocks, self.vine_pots = [], [], []
        self.carry = {}  # Hash -> (actor, position, linked Hashes)

    @cached_property
    def trails(self):
        return flower_trails(self.flowers)

    def hidden(self, iid, t):
        """A Korok seed: its puzzle, and the route when the puzzle has one."""
        _, hide = self.korok_kind.get(int(iid), ('', None))
        korok = {
            'completion_hash': mmh3(f'IsAppearKorok.{iid}'),
            'position': pos(t),
            'type': HIDE_TYPES.get(hide, 'Korok seed'),
            'internalHash': hex(int(iid)),
        }
        route = ROUTES.get(hide)
        return {**korok, **route(self, t)} if route else korok

    def friends(self, iid, t, pairs):
        """Korok friends, `t` where the pair has to be taken; the route from where they wait."""
        korok = {
            'completion_hash': mmh3(f'KorokCarryProgress.{iid}'),
            'position': pos(t),
            'type': 'Korok friends',
            'internalHash': hex(int(iid)),
        }
        start = min(pairs, key=lambda p: dist(p[1], t)) if pairs else None
        if start and dist(start[1], t) < PAIR_NEAR:
            korok['path'] = {'start': pos(start[0]), 'end': pos(t)}
        return korok

    def _acorn(self, t):
        return {'type': 'Acorn in a hole'} if nearest(self.vine_pots, t, POT_NEAR) else {}

    def _trail(self, t):
        """The trail whose last flower is next to the Korok."""
        if not self.trails:
            return {}
        trail = min(self.trails, key=lambda tr: dist(tr[-1], t))
        return {'path': {'flowers': [{'position': pos(f)} for f in trail]}}

    def _race(self, t):
        """From the start block to the goal ring at the Korok."""
        return {'path': {'start': pos(nearest(self.start_blocks, t)), 'end': pos(t)}} if self.start_blocks else {}

    def _glide(self, t):
        """Glide from the start block onto the target."""
        if not (self.start_blocks and self.landing_blocks):
            return {}
        return {'path': {'start': pos(nearest(self.start_blocks, t)), 'end': pos(nearest(self.landing_blocks, t))}}


ROUTES = {ACORN: Puzzles._acorn, TRAIL: Puzzles._trail, RACE: Puzzles._race, GLIDE: Puzzles._glide}


def koroks(hidden_korok, puzzles):
    """(Korok seeds, Korok friends) of MainField.hiddenkorok."""
    seeds = [puzzles.hidden(iid, t) for iid, t in (hidden_korok.get('HiddenKorok') or {}).items()]
    pairs = carry_routes(puzzles.carry)
    friends = [puzzles.friends(iid, t, pairs) for iid, t in (hidden_korok.get('CarryKorok') or {}).items()]
    return seeds, friends


def flower_trails(flowers, link=FLOWER_LINK):
    """Group the Korok trail flowers into trails (flowers closer than `link` to each other) and order each
    from its first flower (TrackingFlowerType 1) to the next nearest, ending at the last (type 2)."""
    n = len(flowers)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n):
        for j in range(i + 1, n):
            if dist(flowers[i][0], flowers[j][0]) < link:
                parent[find(i)] = find(j)
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    return [_trail_order(flowers, idx) for idx in groups.values()]


def _trail_order(flowers, idx):
    first = [i for i in idx if flowers[i][1] == 1]
    cur = first[0] if first else idx[0]
    order, rest = [cur], set(idx) - {cur}
    while rest:
        cur = min(rest, key=lambda i: dist(flowers[i][0], flowers[cur][0]))
        order.append(cur)
        rest.remove(cur)
    return [flowers[i][0] for i in order]


def carry_routes(carry):
    """[(start, destination)] for Korok friends: KorokCarryPassenger_Pair (where they wait) links to its
    KorokCarry_Destination (where the partner is)."""
    out = []
    for g, t, links in carry.values():
        dest = next((carry[d] for d in links if d in carry and carry[d][0] == 'KorokCarry_Destination'), None)
        if g == 'KorokCarryPassenger_Pair' and dest:
            out.append((t, dest[1]))
    return out
