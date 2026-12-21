"""Decode the in-game map tiles (UI/MapTex/MainField/*.sbmaptex) from your own BotW files into WebP tiles.

The map is a 12 x 10 grid of tiles of 1000 x 1000 world units (x -6000..6000, z -5000..5000), in four detail
levels: 3000, 840, 300 and 135 px (the app uses the first three, the 3000 px tiles cut into 750 px pieces).
Each .sbmaptex is Yaz0-compressed BFRES holding one BC1 (sRGB) texture in the Switch's block-linear layout.
Besides the uncovered map, the blueprint shown before a Sheikah Tower is activated is drawn too, and what each tower
uncovers (towerregions.py).
"""

from pathlib import Path

from PIL import Image

from ...core import tiles
from ...core.texture import decode_texture
from . import gamefiles, towerregions
from .towerregions import COLS

LAYERS = ('surface',)
# Bump when the tile choice or drawing changes: installs then redraw their tiles.
TILES_VERSION = 3  # 2: the 3000 px level (00), cut into pieces, 3: the blueprint and what each tower uncovers
# detail level folder -> file prefix: MapTex = 3000 px, MapTex1 = 840 px, MapTex2 = 300 px, MapTex3 = 135 px
LOD_PREFIX = {'00': 'MapTex', '01': 'MapTex1', '02': 'MapTex2', '03': 'MapTex3'}
LODS = ('02', '01', '00')  # the levels the map uses, coarse to fine


BLUEPRINT = '_0'  # the suffix of the tiles of the map before any tower is activated
REGIONS_LOD = '02'  # the level what each tower uncovers is worked out at: 300 px a tile


def read_tile(source):
    """Decode one .sbmaptex."""
    data = gamefiles.yaz0(Path(source).read_bytes())
    at = data.find(b'BRTI')
    if at < 0:
        raise ValueError(f'no BRTI texture in {source}')
    w, h, bgra, _ = decode_texture(data, at)
    return Image.frombytes('RGB', (w, h), bgra, 'raw', 'BGRX')  # straight to RGB: no channel swap, no alpha


def draw_tile(tile):
    """Decode one .sbmaptex and save it (or its pieces). Runs in a worker process."""
    tile.save(read_tile(tile.source))


def tile_file(romfs, lod, spot, suffix=''):
    """Where the game keeps a version of a tile (col, row), or None."""
    return romfs.path(f'UI/MapTex/MainField/{LOD_PREFIX[lod]}_{COLS[spot[0]]}-{spot[1]}{suffix}.sbmaptex', dlc=False)


def tiles_to_draw(romfs, out_dir, lods):
    """The uncovered and the blueprint tiles of each level, the coarse levels first."""
    kinds = (('', out_dir / 'surface'), (BLUEPRINT, out_dir / 'blueprint' / 'surface'))
    return [
        tiles.Tile(str(src), str(folder / lod), lod, col, row)
        for lod in lods
        for suffix, folder in kinds
        for col in range(tiles.COLS)
        for row in range(tiles.ROWS)
        if (src := tile_file(romfs, lod, (col, row), suffix))
    ]


def save_regions(romfs, out_dir):
    """What each tower uncovers, from the 300 px level's versions of each tile: {'surface': the towers}, or {}."""
    towers = towerregions.tile_towers(romfs.glob(f'UI/MapTex/MainField/{LOD_PREFIX[REGIONS_LOD]}_*.sbmaptex'))
    masks = towerregions.regions(
        towers, lambda col, row, suffix: read_tile(tile_file(romfs, REGIONS_LOD, (col, row), suffix))
    )
    return {'surface': tiles.save_regions(out_dir, 'surface', masks)} if masks else {}


def build_tiles(romfs, out_dir, lods=LODS, progress=None, workers=None):
    """Decode the map tiles to out_dir/surface/<lod>/<x>-<y>.webp and the blueprint's to out_dir/blueprint/surface,
    the coarse levels first; the closest level is cut into pieces (tiles.PIECES). Tiles already there are kept. Then
    what each tower uncovers, into out_dir/reveal/surface. Returns the number of tiles.

    UI/MapTex/MainField/<prefix>_<C>-<R>.sbmaptex: column letter Z, A-K (x -6000..6000), row 0-9 (z -5000..5000).
    The file without a suffix is the fully revealed map; `_0` is the unexplored blueprint and the numbered
    ones are partly revealed versions (bit masks of tower regions).
    """
    out_dir = Path(out_dir)
    tiles.clear_old(out_dir, TILES_VERSION)
    todo = tiles_to_draw(romfs, out_dir, lods)
    report = progress or (lambda f, m: None)
    tiles.draw_all(todo, draw_tile, report, workers)
    report(1, 'Finding what each tower uncovers…')
    reveal = save_regions(romfs, out_dir)
    tiles.write_meta(out_dir, tiles.TileSet(TILES_VERSION, list(lods), tiles.PIECES, list(LAYERS), reveal))
    return len(todo)
