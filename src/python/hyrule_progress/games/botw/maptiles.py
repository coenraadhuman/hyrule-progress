"""Decode the in-game map tiles (UI/MapTex/MainField/*.sbmaptex) from your own BotW files into WebP tiles.

The map is a 12 x 10 grid of tiles of 1000 x 1000 world units (x -6000..6000, z -5000..5000), in four detail
levels: 3000, 840, 300 and 135 px (the app uses the first three, the 3000 px tiles cut into 750 px pieces).
Each .sbmaptex is Yaz0-compressed BFRES holding one BC1 (sRGB) texture in the Switch's block-linear layout.
"""

from pathlib import Path

from PIL import Image

from ...core import tiles
from ...core.texture import decode_texture
from . import gamefiles

LAYERS = ('surface',)
# Bump when the tile choice or drawing changes: installs then redraw their tiles.
TILES_VERSION = 2  # 2: the 3000 px level (00), cut into pieces
# detail level folder -> file prefix: MapTex = 3000 px, MapTex1 = 840 px, MapTex2 = 300 px, MapTex3 = 135 px
LOD_PREFIX = {'00': 'MapTex', '01': 'MapTex1', '02': 'MapTex2', '03': 'MapTex3'}
COLS = 'ZABCDEFGHIJK'  # Z is the westmost column
LODS = ('02', '01', '00')  # the levels the map uses, coarse to fine


def draw_tile(tile):
    """Decode one .sbmaptex and save it (or its pieces). Runs in a worker process."""
    data = gamefiles.yaz0(Path(tile.source).read_bytes())
    at = data.find(b'BRTI')
    if at < 0:
        raise ValueError(f'no BRTI texture in {tile.source}')
    w, h, bgra, _ = decode_texture(data, at)
    tile.save(Image.frombytes('RGB', (w, h), bgra, 'raw', 'BGRX'))  # straight to RGB: no channel swap, no alpha


def build_tiles(romfs, out_dir, lods=LODS, progress=None, workers=None):
    """Decode the map tiles to out_dir/surface/<lod>/<x>-<y>.webp, the coarse levels first; the closest level is cut
    into pieces (tiles.PIECES). Tiles already there are kept. Returns the number of tiles.

    UI/MapTex/MainField/<prefix>_<C>-<R>.sbmaptex: column letter Z, A-K (x -6000..6000), row 0-9 (z -5000..5000).
    The file without a suffix is the fully revealed map; `_0` is the unexplored blueprint and the numbered
    ones are partly revealed versions (bit masks of tower regions).
    """
    out_dir = Path(out_dir)
    tiles.clear_old(out_dir, TILES_VERSION)
    todo = [
        tiles.Tile(str(src), str(out_dir / 'surface' / lod), lod, col, row)
        for lod in lods
        for col in range(tiles.COLS)
        for row in range(tiles.ROWS)
        if (src := romfs.path(f'UI/MapTex/MainField/{LOD_PREFIX[lod]}_{COLS[col]}-{row}.sbmaptex', dlc=False))
    ]
    tiles.draw_all(todo, draw_tile, progress or (lambda f, m: None), workers)
    tiles.write_meta(out_dir, tiles.TileSet(TILES_VERSION, list(lods), tiles.PIECES, list(LAYERS)))
    return len(todo)
