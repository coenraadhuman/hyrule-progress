"""Decode the in-game map tiles (UI/Map/MainField/*.bntx.zs) from your own TotK files into PNG tiles.

Layers: G = surface, S = sky, U = depths. Each layer is a 12 x 10 grid of tiles of 1000 x 1000 world
units (x -6000..6000, z -5000..5000), in five detail levels: 00 = 3000 px, 01 = 840 px, 02 = 300 px,
03 = 135 px, 04 = 27 px. Tiles are ASTC compressed (sRGB) in the Switch's block-linear layout.
"""

import functools
from pathlib import Path

from PIL import Image

from ...core import tiles
from ...core.texture import decode_bntx
from . import gamefiles

LAYERS = {'surface': 'G', 'sky': 'S', 'depths': 'U'}
# Bump when the tile choice or drawing changes: installs then redraw their tiles. 2: complete sky tiles
# instead of transparent overlays (two sky tiles were brown squares). 3: pieces named by their place in the grid
# of pieces, as Breath of the Wild's are, so the page draws both games' tiles the same way.
TILES_VERSION = 3


def pick_variants(romfs, prefix):
    """{(layer, lod, col, row): romfs path} choosing the fully revealed, complete variant of each tile.

    Names are <L>_<CC>-<RR>_<LOD> plus suffix parts: region letters (T revealed / F not) and A/B world-state
    letters, e.g. _TT, _T_A, _T_A_A. A tile with fewer parts than its siblings is a transparent overlay
    (just islands, nothing behind them), so the most parts wins first, then the most T, then A over B.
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
        score = (len(parts), letters.count('T') - letters.count('F'), letters.count('A') - letters.count('B'))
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


def draw_tile(folder, tile):
    """Decode one tile from the game files in `folder` and save it. Runs in a worker process."""
    w, h, px = decode_bntx(_romfs(folder).read(tile.source))
    tile.save(Image.frombytes('RGBA', (w, h), px).convert('RGB'))


def build_tiles(romfs, out_dir, lods=LODS, progress=None, workers=None):
    """Decode the chosen map tiles to out_dir/<layer>/<lod>/<col>-<row>.webp, the coarse levels first; the closest
    level is cut into pieces (tiles.PIECES). Tiles already there are kept, so adding a level later only draws that
    level. Returns the number of tiles."""
    out_dir = Path(out_dir)
    tiles.clear_old(out_dir, TILES_VERSION)
    chosen = {k: path for k, path in pick_variants(romfs, 'UI/Map/MainField/').items() if k[1] in lods}
    todo = [
        tiles.Tile(path, str(out_dir / name / lod), lod, col, row)
        for (code, lod, col, row), path in sorted(chosen.items(), key=lambda kv: (lods.index(kv[0][1]), kv[0]))
        for name, c in LAYERS.items()
        if c == code
    ]
    try:
        tiles.draw_all(todo, functools.partial(draw_tile, str(romfs.folder)), progress or (lambda f, m: None), workers)
    finally:
        _romfs.cache_clear()  # (drawn here: the app doesn't keep a second copy of the index)
    tiles.write_meta(out_dir, tiles.TileSet(TILES_VERSION, list(lods), tiles.PIECES, list(LAYERS)))
    return len(todo)
