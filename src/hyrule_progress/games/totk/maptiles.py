"""Decode the in-game map tiles (UI/Map/MainField/*.bntx.zs) from your own TotK files into PNG tiles.

Layers: G = surface, S = sky, U = depths. Each layer is a 12 x 10 grid of tiles of 1000 x 1000 world
units (x -6000..6000, z -5000..5000), in five detail levels: 00 = 3000 px, 01 = 840 px, 02 = 300 px,
03 = 135 px, 04 = 27 px. Tiles are ASTC compressed (sRGB) in the Switch's block-linear layout.
"""

from ...core import tiles
from ...core.texture import decode_bntx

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


# The detail levels the map uses, coarse to fine. 00 (3000 px a tile) is for zooming in as far as the game's own map;
# each of its tiles is cut into PIECES x PIECES pieces so the page loads only the 750 px pieces on screen.
LODS = ('02', '01', '00')
PIECES = {'00': 4}


def build_tiles(romfs, out_dir, lods=LODS, progress=None):
    """Decode the chosen map tiles to out_dir/<layer>/<lod>/<col>-<row>.webp. A level cut into n x n pieces has a
    grid n times as fine: piece (sx, sy) of tile (col, row) is <col * n + sx>-<row * n + sy>.webp. Tiles already there
    are kept, so adding a level later only draws that level. Returns the number of tiles."""
    from pathlib import Path

    out_dir = Path(out_dir)
    report = progress or (lambda f, m: None)
    tiles.clear_old(out_dir, TILES_VERSION)
    chosen = pick_variants(romfs, 'UI/Map/MainField/')
    todo = [
        (name, lod, col, row, path)
        for (code, lod, col, row), path in sorted(chosen.items())
        for name, c in LAYERS.items()
        if c == code and lod in lods
    ]
    from PIL import Image

    for i, (name, lod, col, row, path) in enumerate(todo):
        dest_dir = out_dir / name / lod
        dests = [(i, j, dest_dir / piece) for i, j, piece in tiles.pieces(PIECES.get(lod, 1), col, row)]
        if not all(dest.is_file() for _, _, dest in dests):
            dest_dir.mkdir(parents=True, exist_ok=True)
            w, h, px = decode_bntx(romfs.read(path))
            tiles.save_pieces(Image.frombytes('RGBA', (w, h), px).convert('RGB'), dests)
        report((i + 1) / len(todo), f'Drawing the {name} map… {i + 1}/{len(todo)}')
    tiles.write_meta(out_dir, tiles.TileSet(TILES_VERSION, list(lods), PIECES, list(LAYERS)))
    return len(todo)
