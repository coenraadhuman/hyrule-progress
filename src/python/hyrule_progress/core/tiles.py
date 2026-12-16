"""What both games' map tiles share: each map layer is a 12 x 10 grid of tiles of 1000 x 1000 world units
(x -6000..6000, z -5000..5000), drawn as WebP in a few detail levels; the closest levels are cut into pieces so
the page loads only those on screen. meta.json tells the page how they lie."""

import json
import math
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from .port import read_meta

COLS, ROWS = 12, 10
TILE_WORLD = 1000  # world units a tile covers
ORIGIN = (-6000, -5000)  # the world x, z of tile 0-0's corner
QUALITY = 80  # WebP: the map's fine lines stay sharp at about 1/10 of PNG's size
METHOD = 4  # WebP effort: lower is faster to draw, a little bigger


@dataclass(frozen=True)
class TileSet:
    """A game's tiles: its tile code's version, the detail levels drawn, {level: pieces a side}, the layers."""

    version: int
    lods: list[str]
    pieces: dict[str, int]
    layers: list[str]


def pieces(n, col, row):
    """[(i, j, file name)] of tile (col, row) cut into n x n pieces: piece (i, j) is <col * n + i>-<row * n + j>."""
    return [(i, j, f'{col * n + i}-{row * n + j}.webp') for j in range(n) for i in range(n)]


def save_pieces(img, dests, method=METHOD):
    """Save a tile as the pieces [(i, j, path)] of an n x n cut (one piece: the whole tile), each written whole
    or not at all, so an interrupted setup never leaves half a piece."""
    n = math.isqrt(len(dests))
    w, h = img.size
    for i, j, dest in dests:
        piece = img if n == 1 else img.crop((w * i // n, h * j // n, w * (i + 1) // n, h * (j + 1) // n))
        part = Path(dest).with_name(Path(dest).name + '.part')
        piece.save(part, 'WEBP', quality=QUALITY, method=method)
        part.replace(dest)


def clear_old(out_dir, version):
    """Tiles already drawn are kept so an interrupted setup resumes, but not those drawn by other tile code."""
    out_dir = Path(out_dir)
    if read_meta(out_dir / 'meta.json').get('version', version) != version:
        shutil.rmtree(out_dir, ignore_errors=True)
        out_dir.mkdir(parents=True)


def write_meta(out_dir, tile_set):
    meta = {
        'version': tile_set.version,
        'built': int(time.time()),
        'source': 'game',
        'format': 'webp',
        'lods': list(tile_set.lods),
        'pieces': {lod: tile_set.pieces.get(lod, 1) for lod in tile_set.lods},
        'cols': COLS,
        'rows': ROWS,
        'tile_world': TILE_WORLD,
        'origin': list(ORIGIN),
        'layers': list(tile_set.layers),
    }
    (Path(out_dir) / 'meta.json').write_text(json.dumps(meta))
