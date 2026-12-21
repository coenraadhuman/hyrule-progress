"""Breath of the Wild's Korok seeds (Static.smubin's KorokLocation list, each with its hidden Korok's save flag) and
each one's puzzle, from the placed actors whose signals lead to its hidden Korok (Npc_HiddenKorokGround/Fly). The
Korok has no links of its own: a LinkTagOr 'Create's it, fed by the puzzle's actors through LinkTagAnd/Or/NAnd,
SwitchTimeLag and ActorObserverTag ("this actor is here") tags. The table is in docs/how-it-works.md."""

from typing import Any

from ...core.spots import dist, pos
from .gamefiles import crc
from .mapsections import LOGIC, base, rail_points

SOURCE_TYPES = (  # (actor linked to the Korok, or watched by an ActorObserverTag on its way, type): first match wins
    ('FldObj_KorokGoal_A', 'Race to the goal'),
    ('Obj_Plant_Korok_A', 'Flower trail'),
    ('FldObj_KorokTarget_A', 'Shoot the balloon'),
    ('Obj_KorokPot_A', 'Shoot the acorn'),
    ('FldObj_KorokStoneLift_A', 'Complete the stone pattern'),
    ('Obj_LiftRock', 'Complete the rock circle'),
    ('IceWall', 'Melt the ice block'),
    ('Obj_KorokIronRock_A', 'Metal cube puzzle'),
    ('FldObj_PushRock', 'Block puzzle'),
    ('Obj_BoxIron_A', 'Block puzzle'),
    ('FidObj_TorchStand', 'Light the torches'),
    ('Obj_Plant_IvyBurn_A', 'Burn the vines'),
    ('BrokenSnowBall', 'Roll a snowball here'),
)
PINWHEEL = 'FldObj_KorokPinwheel'
PINWHEELS = {'Shoot the balloon': 'Pinwheel balloons', 'Shoot the acorn': 'Pinwheel acorns'}  # (with a pinwheel near)
OFFERINGS = ('Item_Fruit_', 'Item_Boiled', 'Item_Ore_')  # watched next to an Obj_KorokPlate_A: an offering plate
FRUIT_TREES = ('Obj_TreeApple', 'Obj_TreeCactusMini', 'Obj_TreeDorian', 'Obj_TreePalm')  # or a tree missing its fruit
NEARBY = (PINWHEEL, 'Obj_KorokPlate', 'Obj_Plant_KorokColor', *FRUIT_TREES)  # looked up by position
FLOWER = 'Obj_Plant_Korok_A'
GOAL, START = 'FldObj_KorokGoal_A', 'FldObj_KorokStartingBlock'
CELL = 50  # m: the grid the NEARBY actors are kept in
MAX_TAGS = 4  # logic tags between one trail flower and the next, at most
MAX_FLOWERS = 60  # flowers in a trail, at most


def koroks(static, flags, puzzles):
    """The Korok seeds the save has a flag for, each with its puzzle (and the path it takes, when it has one)."""
    found = (k for k in static.get('KorokLocation', []) if k.get('Flag') in flags)
    return [_seed(k, puzzles) for k in found]


def _seed(k, puzzles):
    number = k['Flag'].rsplit('_', 1)[-1]
    actor = puzzles.links.by_hash.get(int(number) if number.isdigit() else None)
    kind, path = puzzles(actor) if actor else (None, None)
    seed = {'completion_hash': crc(k['Flag']), 'position': pos(k['Translate'])}
    return seed | ({'type': kind} if kind else {}) | ({'path': path} if path else {})


class KorokPuzzles:
    """The puzzle of each hidden Korok: `puzzles(korok actor)` -> (type or None, path). `links`: who links to what
    among the placed actors `objs`; `rails`: placed_actors' rails, for the loop a moving light flies."""

    def __init__(self, links, objs, rails=None):
        self.links, self.rails = links, rails or {}
        self.grid = {}
        for o in (o for o in objs if o['UnitConfigName'].startswith(NEARBY)):
            self.grid.setdefault(_cell(o['Translate']), []).append(o)
        # flower trails: each flower 'Create's the next one (through a LinkTag and a SwitchTimeLag)
        self.prev_flower: dict[int, dict[str, Any]] = {}  # flower HashId -> the flower before it
        for o in (o for o in objs if base(o['UnitConfigName']) == FLOWER):
            for n in (n for n in self._next_flowers(o) if n is not o):  # (a flower also re-creates itself)
                self.prev_flower.setdefault(n['HashId'], o)

    def __call__(self, k):
        p = k.get('!Parameters') or {}
        if p.get('IsHiddenKorokLiftAppear'):
            return 'Lift the rock', None
        if p.get('IsInvisibleKorok') and k.get('LinksToRail'):
            return 'Moving light', self._loop(k)
        actors, watched = self.links.sources(k['HashId'])
        names = {base(o['UnitConfigName']) for o in actors} | watched
        kind = next((ty for prefix, ty in SOURCE_TYPES if any(n.startswith(prefix) for n in names)), None)
        if kind:
            return self._linked(kind, k, actors)
        return self._unlinked(k, actors, watched), None

    def near(self, t, prefix, r):
        """Whether one of the NEARBY actors named `prefix` is within `r` metres of `t`."""
        cx, cz = _cell(t)
        around = (o for i in (-1, 0, 1) for j in (-1, 0, 1) for o in self.grid.get((cx + i, cz + j), ()))
        return any(o['UnitConfigName'].startswith(prefix) and dist(o['Translate'], t) < r for o in around)

    def _linked(self, kind, k, actors):
        if kind == 'Race to the goal':
            return kind, self._race(actors)
        if kind == 'Flower trail':
            return kind, self._trail(actors)
        if kind in PINWHEELS and self.near(k['Translate'], PINWHEEL, 10):
            return PINWHEELS[kind], None
        return kind, None

    def _unlinked(self, k, actors, watched):
        """A puzzle no actor of its own links to: known by what is around the Korok."""
        t, p = k['Translate'], k.get('!Parameters') or {}
        areas = [o for o in actors if o['UnitConfigName'] == 'Area']
        if any(n.startswith(OFFERINGS) for n in watched) and self.near(t, 'Obj_KorokPlate', 15):
            return 'Offering plate'
        if any(n.startswith('Item_Fruit_') for n in watched) and self.near(t, FRUIT_TREES, 20):
            return 'Matching fruit trees'  # one tree or cactus of a group is missing its fruit
        if any((o.get('!Parameters') or {}).get('Shape') == 'Cylinder' for o in areas):
            return 'Dive into the lily pads'  # a 3 m wide ring on the water, 7.6 m under the Korok
        if areas and self.near(t, 'Obj_Plant_KorokColor', 20):
            return 'Flower patches in order'  # patches of 1 to 5 flowers, each in its own Area
        if p.get('IsAppearCheck') and not watched and len(areas) == len(actors):
            return 'Glowing light'  # a sparkle that turns into the Korok when touched
        return None

    def _loop(self, k):
        """An invisible Korok running along a rail, leaving sparkles: the rail is the loop it flies."""
        rail = self.rails.get(k['LinksToRail'][0].get('DestUnitHashId'))
        loop = rail and rail_points(rail)
        return loop and {'loop': loop}

    def _race(self, actors):
        """The goal ring links to its starting block (Reference)."""
        goal = next(o for o in actors if base(o['UnitConfigName']) == GOAL)
        blocks = [self.links.by_hash.get(link.get('DestUnitHashId')) for link in goal.get('LinksToObj') or ()]
        start = next((b for b in blocks if b and b['UnitConfigName'].startswith(START)), None)
        return start and {'start': pos(start['Translate']), 'end': pos(goal['Translate'])}

    def _trail(self, actors):
        """The last flower (IsLastKorokFlower) creates the Korok; the ones before it, back to the first."""
        trail = [next(o for o in actors if base(o['UnitConfigName']) == FLOWER)]
        while trail[-1]['HashId'] in self.prev_flower and len(trail) < MAX_FLOWERS:
            before = self.prev_flower[trail[-1]['HashId']]
            if before in trail:  # the last flower also re-creates the first (the trail starts over)
                break
            trail.append(before)
        return len(trail) > 1 and {'flowers': [{'position': pos(f['Translate'])} for f in reversed(trail)]}

    def _next_flowers(self, o, depth=0, seen=None):
        seen = seen if seen is not None else set()
        for link in o.get('LinksToObj') or ():
            d = self.links.by_hash.get(link.get('DestUnitHashId'))
            if not d or d['HashId'] in seen:
                continue
            seen.add(d['HashId'])
            flower = base(d['UnitConfigName']) == FLOWER
            if flower and link.get('DefinitionName') == 'Create':
                yield d
            elif not flower and d['UnitConfigName'].startswith(LOGIC) and depth < MAX_TAGS:
                yield from self._next_flowers(d, depth + 1, seen)


def _cell(t):
    return int(t[0] // CELL), int(t[2] // CELL)
