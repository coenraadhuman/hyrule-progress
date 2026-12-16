"""Decode the in-game map tiles (UI/MapTex/MainField/*.sbmaptex) from your own BotW files into WebP tiles.

The map is a 12 x 10 grid of tiles of 1000 x 1000 world units (x -6000..6000, z -5000..5000), in four detail
levels: 3000, 840, 300 and 135 px (the app uses the first three, the 3000 px tiles cut into 750 px pieces).
Each .sbmaptex is Yaz0-compressed BFRES holding one BC1 (sRGB) texture in the Switch's block-linear layout.
"""

import os
import sys

from ...core import tiles
from ...core.texture import decode_texture

LAYERS = ('surface',)
# Bump when the tile choice or drawing changes: installs then redraw their tiles.
TILES_VERSION = 2  # 2: the 3000 px level (00), cut into pieces
# detail level folder -> file prefix: MapTex = 3000 px, MapTex1 = 840 px, MapTex2 = 300 px, MapTex3 = 135 px
LOD_PREFIX = {'00': 'MapTex', '01': 'MapTex1', '02': 'MapTex2', '03': 'MapTex3'}
COLS = 'ZABCDEFGHIJK'  # Z is the westmost column
# Levels cut into n x n pieces: a whole 3000 px tile is 36 MB in the browser once decoded; 750 px pieces load
# only where you look. Piece (i, j) of tile (col, row) is <col * n + i>-<row * n + j>.webp.
PIECES = {'00': 4}
# The work a tile of each level takes, for the progress bar (about its pixels)
LOD_COST = {'00': 100, '01': 8, '02': 1, '03': 0.2}
# WebP effort: for the big tiles method 2 took 0.5 s instead of 1.9 s for about the same file size (a 3000 px tile)
WEBP_METHOD = {'00': 2}


def _pieces(lod, col, row):
    return tiles.pieces(PIECES.get(lod, 1), col, row)


def draw_tile(src, dest_dir, lod, col, row):
    """Decode one .sbmaptex and save it (or its pieces) as WebP in dest_dir. Runs in a worker process."""
    from pathlib import Path

    from PIL import Image

    from . import gamefiles

    dest_dir = Path(dest_dir)
    data = gamefiles.yaz0(Path(src).read_bytes())
    at = data.find(b'BRTI')
    if at < 0:
        raise ValueError(f'no BRTI texture in {src}')
    w, h, bgra, _ = decode_texture(data, at)
    img = Image.frombytes('RGB', (w, h), bgra, 'raw', 'BGRX')  # straight to RGB: no channel swap, no alpha
    dests = [(i, j, dest_dir / name) for i, j, name in _pieces(lod, col, row)]
    tiles.save_pieces(img, dests, method=WEBP_METHOD.get(lod, tiles.METHOD))
    return lod


def _workers():
    return max(1, min(os.cpu_count() or 1, 8))


def build_tiles(romfs, out_dir, lods=('02', '01', '00'), progress=None, workers=None):
    """Decode the map tiles to out_dir/surface/<lod>/<x>-<y>.webp. Returns the number of tiles.

    UI/MapTex/MainField/<prefix>_<C>-<R>.sbmaptex: column letter Z, A-K (x -6000..6000), row 0-9 (z -5000..5000).
    The file without a suffix is the fully revealed map; `_0` is the unexplored blueprint and the numbered
    ones are partly revealed versions (bit masks of tower regions). Tiles are drawn in parallel processes (the
    Yaz0 and the tile decoding are Python), the cheap levels first; tiles already there are kept.
    """
    from pathlib import Path

    out_dir = Path(out_dir)
    report = progress or (lambda f, m: None)
    tiles.clear_old(out_dir, TILES_VERSION)
    todo = []
    for lod in lods:
        dest_dir = out_dir / 'surface' / lod
        dest_dir.mkdir(parents=True, exist_ok=True)
        for col in range(tiles.COLS):
            for row in range(tiles.ROWS):
                src = romfs.path(f'UI/MapTex/MainField/{LOD_PREFIX[lod]}_{COLS[col]}-{row}.sbmaptex', dlc=False)
                if src and not all((dest_dir / name).is_file() for _, _, name in _pieces(lod, col, row)):
                    todo.append((str(src), str(dest_dir), lod, col, row))
    total = sum(LOD_COST[t[2]] for t in todo) or 1
    done: list[float] = [0, 0]  # cost of the tiles drawn, tiles drawn

    def finished(lod):
        done[0] += LOD_COST[lod]
        done[1] += 1
        report(done[0] / total, f'Drawing the map… {done[1]}/{len(todo)}')

    rest = todo
    if len(todo) > 1 and (workers or _workers()) > 1:
        import concurrent.futures as cf
        import multiprocessing
        from concurrent.futures.process import BrokenProcessPool

        try:
            # spawn on every system: the app runs other threads, which fork doesn't go well with
            with cf.ProcessPoolExecutor(workers or _workers(), mp_context=multiprocessing.get_context('spawn')) as pool:
                futures = {pool.submit(draw_tile, *t): t for t in todo}
                for f in cf.as_completed(futures):
                    finished(f.result())
            rest = []
        except (OSError, BrokenProcessPool) as e:  # no worker processes here: draw what's left in this one
            print(f'Map tiles: parallel drawing failed ({e}), drawing one by one', file=sys.stderr)
            rest = [t for t in todo if not all((Path(t[1]) / name).is_file() for _, _, name in _pieces(*t[2:]))]
    for t in rest:
        finished(draw_tile(*t))
    tiles.write_meta(out_dir, tiles.TileSet(TILES_VERSION, list(lods), PIECES, list(LAYERS)))
    return len(todo)
