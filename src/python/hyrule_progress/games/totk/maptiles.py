"""Decode the in-game map tiles (UI/Map/MainField/*.bntx.zs) from your own TotK files into PNG tiles.

Layers: G = surface, S = sky, U = depths. Each layer is a 12 x 10 grid of tiles of 1000 x 1000 world
units (x -6000..6000, z -5000..5000), in five detail levels: 00 = 3000 px, 01 = 840 px, 02 = 300 px,
03 = 135 px, 04 = 27 px. Tiles are ASTC compressed (sRGB) in the Switch's block-linear layout.
Besides the uncovered map, the blueprint of the surface and the sky shown before a Skyview Tower is activated is
drawn too, and what each tower uncovers (towerregions.py).
"""

import functools
from pathlib import Path

from PIL import Image

from ...core import tiles
from ...core.texture import decode_bntx
from . import gamefiles, towerregions

LAYERS = {'surface': 'G', 'sky': 'S', 'depths': 'U'}
# Bump when the tile choice or drawing changes: installs then redraw their tiles. 2: complete sky tiles
# instead of transparent overlays (two sky tiles were brown squares). 3: pieces named by their place in the grid
# of pieces, as Breath of the Wild's are, so the page draws both games' tiles the same way. 4: the blueprint and
# what each tower uncovers.
TILES_VERSION = 4
TILES = 'UI/Map/MainField/'
MASKS = 'UI/Map/MainFieldOpenMask/G_OpenMask_'  # each Skyview Tower's region of the surface
# The layers the towers uncover; the Depths are lit up around the Lightroots instead.
UNCOVERED = ('surface', 'sky')


def pick_variants(romfs, prefix, shown='T'):
    """{(layer, lod, col, row): romfs path} choosing the complete variant of each tile with every region `shown`
    (T: revealed), or none (F: the blueprint).

    Names are <L>_<CC>-<RR>_<LOD> plus suffix parts: region letters (T revealed / F not) and A/B world-state
    letters, e.g. _TT, _T_A, _T_A_A. A tile with fewer parts than its siblings is a transparent overlay
    (just islands, nothing behind them), so the most parts wins first, then the most `shown`, then A over B.
    """
    import re

    rx = re.compile(r'([GSU])_(\d\d)-(\d\d)_(\d\d)((?:_[TFAB]+)*)\.bntx\.zs$')
    best = {}
    for path in romfs.find(prefix):
        m = rx.search(path)
        if not m:
            continue
        layer, col, row, lod, suffix = m.groups()
        parts = [x for x in suffix.split('_') if x]
        letters = ''.join(parts)
        regions = letters.replace('A', '').replace('B', '')
        score = (len(parts), 2 * regions.count(shown) - len(regions), letters.count('A') - letters.count('B'))
        key = (layer, lod, int(col), int(row))
        if key not in best or score > best[key][0]:
            best[key] = (score, path)
    return {k: v[1] for k, v in best.items()}


# The detail levels the map uses, coarse to fine: 00 (3000 px a tile) is for zooming in as far as the game's own map.
LODS = ('02', '01', '00')


@functools.lru_cache(maxsize=1)
def _romfs(folder):
    """The game files, opened once in each worker process (reading their index takes a second)."""
    return gamefiles.Romfs(folder)


def read_tile(romfs, path):
    """Decode one tile (or mask) as it is: RGBA."""
    w, h, px = decode_bntx(romfs.read(path))
    return Image.frombytes('RGBA', (w, h), px)


def draw_tile(folder, tile):
    """Decode one tile from the game files in `folder` and save it. Runs in a worker process."""
    tile.save(read_tile(_romfs(folder), tile.source).convert('RGB'))


def tiles_to_draw(romfs, out_dir, lods):
    """The uncovered tiles of each layer and the blueprint's of the surface and the sky, the coarse levels first."""
    kinds = (('T', out_dir, LAYERS), ('F', out_dir / 'blueprint', UNCOVERED))
    todo = [
        tiles.Tile(path, str(folder / name / lod), lod, col, row)
        for shown, folder, names in kinds
        for (code, lod, col, row), path in sorted(pick_variants(romfs, TILES, shown).items())
        for name in names
        if lod in lods and LAYERS[name] == code
    ]
    return sorted(todo, key=lambda t: lods.index(t.lod))


def save_regions(romfs, out_dir):
    """What each tower uncovers, laid on the map by the 135 px level's versions of each tile: {layer: the towers}
    of the surface and the sky, or {}."""
    versions = towerregions.tile_versions(romfs.find(TILES), LAYERS['surface'])
    masks = {
        tower: read_tile(romfs, path).getchannel('A')
        for tower, path in towerregions.tower_masks(romfs.find(MASKS)).items()
    }
    laid = towerregions.regions(versions, lambda path: read_tile(romfs, path).convert('RGB'), masks)
    return {layer: tiles.save_regions(out_dir, layer, laid) for layer in UNCOVERED} if laid else {}


def build_tiles(romfs, out_dir, lods=LODS, progress=None, workers=None):
    """Decode the chosen map tiles to out_dir/<layer>/<lod>/<col>-<row>.webp and the blueprint's to
    out_dir/blueprint/<layer>, the coarse levels first; the closest level is cut into pieces (tiles.PIECES). Tiles
    already there are kept, so adding a level later only draws that level. Then what each tower uncovers, into
    out_dir/reveal/<layer>. Returns the number of tiles."""
    out_dir = Path(out_dir)
    tiles.clear_old(out_dir, TILES_VERSION)
    todo = tiles_to_draw(romfs, out_dir, lods)
    report = progress or (lambda f, m: None)
    try:
        tiles.draw_all(todo, functools.partial(draw_tile, str(romfs.folder)), report, workers)
    finally:
        _romfs.cache_clear()  # (drawn here: the app doesn't keep a second copy of the index)
    report(1, 'Finding what each tower uncovers…')
    reveal = save_regions(romfs, out_dir)
    tiles.write_meta(out_dir, tiles.TileSet(TILES_VERSION, list(lods), tiles.PIECES, list(LAYERS), reveal))
    return len(todo)
