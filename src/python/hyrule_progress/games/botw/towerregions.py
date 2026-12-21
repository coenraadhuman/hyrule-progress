"""Which Sheikah Tower uncovers each part of Breath of the Wild's map, worked out from the game's own map tiles.

Besides the uncovered tile and the blueprint (`_0`), a tile that more than one tower uncovers comes in a version for
each set of those towers, `_<bits>`, where bit i is Tower i + 1 (bit 0 is Tower01). A pixel is a tower's where that
tower's own version looks like the uncovered tile rather than the blueprint. A tile only one tower uncovers has no
such versions: it is the tower that most of its neighbours' facing edges belong to.
"""

import re
from collections import Counter
from collections.abc import Callable, Iterable

from PIL import Image, ImageChops

from ...core import tiles

Spot = tuple[int, int]  # a tile's (col, row)
Load = Callable[[int, int, str], Image.Image]  # a tile's version by its suffix: '' uncovered, '_0' the blueprint

COLS = 'ZABCDEFGHIJK'  # the tile names' columns, west to east
VERSION = re.compile(r'/MapTex2_([A-Z])-(\d)(?:_(\d+))?\.sbmaptex$')  # the 300 px level; `_<bits>-<n>`: a town's stage
SHOWN = 8  # how much closer to the uncovered tile than to the blueprint a pixel looks, to be the tower's
NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))
ON = 255


def tower_name(bit: int) -> str:
    return f'Tower{bit + 1:02d}'


def bits(towers: int) -> list[int]:
    return [b for b in range(towers.bit_length()) if towers >> b & 1]


def tile_towers(names: Iterable[str]) -> dict[Spot, int]:
    """{(col, row): the bits of the towers its versions are named by} of every tile with versions in `names`."""
    towers: dict[Spot, int] = {}
    for m in filter(None, map(VERSION.search, names)):
        spot = (COLS.index(m[1]), int(m[2]))
        towers[spot] = towers.get(spot, 0) | int(m[3] or 0)
    return towers


def shown(own: Image.Image, blueprint: Image.Image, uncovered: Image.Image) -> Image.Image:
    """ON where a tower's own version of a tile looks like the uncovered tile rather than the blueprint."""
    from_blueprint = ImageChops.difference(own, blueprint).convert('L')
    from_uncovered = ImageChops.difference(own, uncovered).convert('L')
    return ImageChops.subtract(from_blueprint, from_uncovered).point(lambda v: ON if v > SHOWN else 0)


class RegionMap:
    """A mask of the whole map for each tower (by its bit), filled in tile by tile."""

    def __init__(self, px: int) -> None:
        self.px = px
        self.masks: dict[int, Image.Image] = {}
        self.owner: dict[Spot, int] = {}  # the tiles only one tower uncovers

    def mask(self, bit: int) -> Image.Image:
        if bit not in self.masks:
            self.masks[bit] = Image.new('L', (tiles.COLS * self.px, tiles.ROWS * self.px))
        return self.masks[bit]

    def box(self, spot: Spot) -> tuple[int, int, int, int]:
        x, y = spot[0] * self.px, spot[1] * self.px
        return x, y, x + self.px, y + self.px

    def split(self, spot: Spot, towers: int, load: Load) -> None:
        """Share a tile out among the towers it is named by."""
        blueprint, uncovered = load(*spot, '_0'), load(*spot, '')
        for bit in bits(towers):
            self.mask(bit).paste(shown(load(*spot, f'_{1 << bit}'), blueprint, uncovered), self.box(spot)[:2])

    def give(self, spot: Spot, bit: int) -> None:
        self.owner[spot] = bit
        self.mask(bit).paste(ON, self.box(spot))

    def edge(self, spot: Spot, side: Spot) -> Counter[int]:
        """The pixels of each tower along a tile's edge on `side`."""
        x0, y0, x1, y1 = self.box(spot)
        dx, dy = side
        line = (x1 - 1 if dx > 0 else x0, y1 - 1 if dy > 0 else y0, x0 + 1 if dx < 0 else x1, y0 + 1 if dy < 0 else y1)
        return Counter({bit: m.crop(line).histogram()[ON] for bit, m in self.masks.items()})

    def votes(self, spot: Spot, towers: dict[Spot, int]) -> Counter[int]:
        """The towers along the edges of the neighbours that face a tile."""
        votes: Counter[int] = Counter()
        for dc, dr in NEIGHBOURS:
            beside = (spot[0] + dc, spot[1] + dr)
            if beside in self.owner:
                votes[self.owner[beside]] += self.px
            elif towers.get(beside):
                votes.update(self.edge(beside, (-dc, -dr)))
        return +votes

    def fill(self, lone: set[Spot], towers: dict[Spot, int]) -> None:
        """Give each one-tower tile its tower, those beside a known tower first, until no more can be."""
        while placed := {s: v.most_common(1)[0][0] for s in lone if (v := self.votes(s, towers))}:
            for spot, bit in placed.items():
                self.give(spot, bit)
            lone -= placed.keys()


def regions(towers: dict[Spot, int], load: Load) -> dict[str, Image.Image]:
    """{tower's name (Tower01...): a mask of the whole map, ON where it uncovers it}, at the tiles' own size."""
    shared = {s: t for s, t in towers.items() if t}
    if not shared:
        return {}
    region_map = RegionMap(load(*next(iter(shared)), '').width)
    for spot, tile in shared.items():
        region_map.split(spot, tile, load)
    region_map.fill({s for s, t in towers.items() if not t}, towers)
    return {tower_name(bit): mask for bit, mask in sorted(region_map.masks.items())}
