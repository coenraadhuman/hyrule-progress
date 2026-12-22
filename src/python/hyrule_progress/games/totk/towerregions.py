"""What each Skyview Tower uncovers of Tears of the Kingdom's map: the game's own mask of each tower's region
(UI/Map/MainFieldOpenMask/G_OpenMask_<NN>, white where Tower<NN> uncovers the surface), laid on the map.

A mask is a whole number of tiles of the 135 px level wide and high, but doesn't say where it lies. The tiles do:
each comes in a version for every set of the towers that uncover it, named by a letter per tower (T uncovered, F
not). A tower's part of a tile is where the version with only its letter T looks like the uncovered tile rather
than the blueprint (all F), so a mask lies where the most of it matches one tower's part of each tile under it.
The sky's islands lie in the same regions (its own masks are the islands of each), so the surface's serve both.
"""

import re
from collections.abc import Callable, Iterable

from PIL import Image, ImageChops

from ...core import tiles
from ...core.regions import ON, shown

Spot = tuple[int, int]  # a tile's (col, row)
Versions = dict[str, str]  # a tile's versions: {letters, e.g. 'TF': where the game keeps it}
Load = Callable[[str], Image.Image]

LOD = '03'  # the level the masks are drawn at: 135 px a tile
VERSION = re.compile(r'/([GSU])_(\d\d)-(\d\d)_(\d\d)_([TF]+)((?:_[AB]+)*)\.bntx\.zs$')
MASK_NAME = re.compile(r'OpenMask_(\d\d)')
HALF = 128  # the alpha above which a mask's pixel counts as the tower's when laying it


def tile_versions(paths: Iterable[str], layer: str) -> dict[Spot, Versions]:
    """{(col, row): {letters: path}} of a layer's (G, S) tiles at the masks' level. Of the versions with the same
    letters: the one with the most parts (the others are overlays), then world state A over B."""
    best: dict[tuple[Spot, str], tuple[tuple[int, int], str]] = {}
    for path in paths:
        m = VERSION.search(path)
        if not m or m[1] != layer or m[4] != LOD:
            continue
        key, state = ((int(m[2]), int(m[3])), m[5]), m[6]
        score = (state.count('_'), state.count('A') - state.count('B'))
        if key not in best or score > best[key][0]:
            best[key] = (score, path)
    versions: dict[Spot, Versions] = {}
    for (spot, letters), (_, path) in best.items():
        versions.setdefault(spot, {})[letters] = path
    return versions


def tower_masks(paths: Iterable[str]) -> dict[str, str]:
    """{tower's name (Tower01...): where the game keeps its mask}."""
    return {f'Tower{m[1]}': path for path in paths if (m := MASK_NAME.search(path))}


def parts(versions: Versions, load: Load) -> list[Image.Image]:
    """Each tower's part of a tile (black and white), in the order of its letters; none when a version it needs is
    missing."""
    n = len(next(iter(versions)))
    needed = ['F' * k + 'T' + 'F' * (n - k - 1) for k in range(n)]
    if not {'F' * n, 'T' * n, *needed} <= versions.keys():
        return []
    blueprint, uncovered = load(versions['F' * n]), load(versions['T' * n])
    return [shown(load(versions[letters]), blueprint, uncovered).convert('1') for letters in needed]


def fit(piece: Image.Image, tile_parts: list[Image.Image]) -> int:
    """How well a mask's piece over a tile matches one tower's part of it (both black and white): its pixels that
    match, less those that don't (all of them, on a tile no tower uncovers)."""
    on = piece.histogram()[ON]
    if not on or not tile_parts:
        return -on
    return max(
        2 * ImageChops.logical_and(piece, part).histogram()[ON] - ImageChops.logical_xor(piece, part).histogram()[ON]
        for part in tile_parts
    )


def place(mask: Image.Image, tile_parts: dict[Spot, list[Image.Image]], px: int) -> Spot:
    """The tile a mask's top left corner lies on: where its pieces fit the tiles under them best."""
    shape = mask.point(lambda v: ON if v >= HALF else 0).convert('1')
    wide, high = mask.width // px, mask.height // px

    def score(at: Spot) -> int:
        return sum(
            fit(shape.crop((i * px, j * px, (i + 1) * px, (j + 1) * px)), tile_parts.get((at[0] + i, at[1] + j), []))
            for i in range(wide)
            for j in range(high)
        )

    return max(((c, r) for r in range(tiles.ROWS - high + 1) for c in range(tiles.COLS - wide + 1)), key=score)


def regions(versions: dict[Spot, Versions], load: Load, masks: dict[str, Image.Image]) -> dict[str, Image.Image]:
    """{tower's name: its mask laid on the whole map}, from {tower's name: its mask}."""
    tile_parts = {spot: p for spot, v in versions.items() if (p := parts(v, load))}
    if not tile_parts:
        return {}
    px = next(iter(tile_parts.values()))[0].width
    laid = {}
    for name, mask in masks.items():
        col, row = place(mask, tile_parts, px)
        layer = Image.new('L', (tiles.COLS * px, tiles.ROWS * px))
        layer.paste(mask, (col * px, row * px))
        laid[name] = layer
    return laid
