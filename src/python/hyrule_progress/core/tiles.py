"""What both games' map tiles share: each map layer is a 12 x 10 grid of tiles of 1000 x 1000 world units
(x -6000..6000, z -5000..5000), drawn as WebP in a few detail levels; the closest levels are cut into pieces so
the page loads only those on screen. A layer the towers uncover also has its blueprint tiles (blueprint/<layer>)
and a mask of the whole layer for each tower (reveal/<layer>/<tower>.png). meta.json tells the page how they lie."""

import concurrent.futures as cf
import json
import logging
import math
import multiprocessing
import os
import shutil
import time
from collections.abc import Callable
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass, field
from pathlib import Path

from PIL.Image import Image

from .port import read_meta

COLS, ROWS = 12, 10
TILE_WORLD = 1000  # world units a tile covers
ORIGIN = (-6000, -5000)  # the world x, z of tile 0-0's corner
QUALITY = 80  # WebP: the map's fine lines stay sharp at about 1/10 of PNG's size
METHOD = 4  # WebP effort: lower is faster to draw, a little bigger
# The 3000 px level is most of setup's drawing, so it takes WebP's quickest effort: 0.40 s instead of 0.65 s a tile
# (method 2) at the same sharpness, for files about a third bigger. Its tiles are cut into 4 x 4 pieces: a whole one
# is 36 MB in the browser once decoded; 750 px pieces load only where you look.
LEVEL_METHOD = {'00': 0}
PIECES = {'00': 4}
LEVEL_COST = {'00': 100, '01': 8, '02': 1}  # the work a tile of each level takes (about its pixels): the progress bar
MAX_WORKERS = 8

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class TileSet:
    """A game's tiles: its tile code's version, the detail levels drawn, {level: pieces a side}, the layers, and
    {layer: the towers that uncover it} of the layers with blueprint tiles and towers' masks."""

    version: int
    lods: list[str]
    pieces: dict[str, int]
    layers: list[str]
    reveal: dict[str, list[str]] = field(default_factory=dict)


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


@dataclass(frozen=True)
class Tile:
    """One tile to draw: where the game keeps it, the folder of its level, its level and its place in the grid."""

    source: str
    dest_dir: str
    lod: str
    col: int
    row: int

    def dests(self) -> list[tuple[int, int, Path]]:
        n = PIECES.get(self.lod, 1)
        return [(i, j, Path(self.dest_dir) / name) for i, j, name in pieces(n, self.col, self.row)]

    def drawn(self) -> bool:
        return all(dest.is_file() for _, _, dest in self.dests())

    def save(self, img) -> None:
        Path(self.dest_dir).mkdir(parents=True, exist_ok=True)
        save_pieces(img, self.dests(), method=LEVEL_METHOD.get(self.lod, METHOD))


def draw_all(todo: list[Tile], draw: Callable[[Tile], None], report, workers: int | None = None) -> None:
    """draw() each tile not drawn yet, in worker processes when there is more than one (decoding a tile is slow
    Python), one by one in this process when they can't be started. `draw` must be importable by a worker."""
    todo = [t for t in todo if not t.drawn()]
    workers = workers or max(1, min(os.cpu_count() or 1, MAX_WORKERS))
    progress = _Progress(todo, report)
    if len(todo) > 1 and workers > 1:
        _draw_in_workers(todo, draw, progress, workers)
    for tile in [t for t in todo if not t.drawn()]:
        draw(tile)
        progress.drawn(tile)


def _draw_in_workers(todo, draw, progress, workers):
    try:  # spawn on every system: the app runs other threads, which fork doesn't go well with
        with cf.ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context('spawn')) as pool:
            futures = {pool.submit(draw, t): t for t in todo}
            for done in cf.as_completed(futures):
                done.result()
                progress.drawn(futures[done])
    except (OSError, BrokenProcessPool) as e:
        log.warning('Map tiles: drawing in worker processes failed (%s), drawing the rest one by one', e)


class _Progress:
    """How far the drawing is, by the work each tile takes."""

    def __init__(self, todo, report):
        self.report, self.tiles = report, len(todo)
        self.total = sum(LEVEL_COST.get(t.lod, 1) for t in todo) or 1
        self.cost = self.count = 0

    def drawn(self, tile):
        self.count += 1
        self.cost += LEVEL_COST.get(tile.lod, 1)
        self.report(self.cost / self.total, f'Drawing the map… {self.count}/{self.tiles}')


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
        'reveal': tile_set.reveal,
    }
    (Path(out_dir) / 'meta.json').write_text(json.dumps(meta))


def save_regions(out_dir, layer: str, masks: dict[str, Image]) -> list[str]:
    """Save each tower's mask of a layer (white where it uncovers the map) as reveal/<layer>/<tower>.png; the towers'
    names, sorted."""
    folder = Path(out_dir) / 'reveal' / layer
    folder.mkdir(parents=True, exist_ok=True)
    for name, mask in masks.items():
        mask.save(folder / f'{name}.png', optimize=True)
    return sorted(masks)
