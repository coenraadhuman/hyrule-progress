"""Tears of the Kingdom's map tiles: which of the game's tile variants is drawn, and where each tile goes."""

import json
from pathlib import Path

import pytest
from PIL import Image
from totk_romfs import game_romfs

from hyrule_progress.games.totk import gamefiles, maptiles

TILES = 'UI/Map/MainField/'
PX = 8  # the made-up tiles' size


class FakeRomfs:
    """The map tiles a romfs has: their paths."""

    def __init__(self, paths: list[str]):
        self.paths = paths

    def find(self, prefix: str, suffix: str = '') -> list[str]:
        return sorted(p for p in self.paths if p.startswith(prefix) and p.endswith(suffix))


@pytest.fixture(autouse=True)
def decoded(monkeypatch: pytest.MonkeyPatch) -> list[bytes]:
    """Every tile decodes to a small grey picture; the tiles decoded."""
    seen: list[bytes] = []

    def decode(data: bytes, mode: str = 'RGBA') -> Image.Image:
        seen.append(data)
        return Image.new(mode, (PX, PX), (90, 90, 90, 255)[: len(mode)])

    monkeypatch.setattr(maptiles, 'decode_bntx', decode)
    return seen


def romfs(folder: Path, names: list[str]) -> gamefiles.Romfs:
    """Made-up game files with these tiles (their own names as their data)."""
    return gamefiles.Romfs(game_romfs(folder, {f'{TILES}{n}': n.encode() for n in names}))


def test_the_complete_revealed_variant_of_each_tile_is_drawn():
    rf = FakeRomfs(
        [
            f'{TILES}S_03-04_02_T.bntx.zs',  # an overlay: just islands
            f'{TILES}S_03-04_02_T_A.bntx.zs',
            f'{TILES}S_03-04_02_F_A.bntx.zs',  # not revealed
            f'{TILES}S_03-04_02_T_B.bntx.zs',
            f'{TILES}G_00-00_01.bntx.zs',
            f'{TILES}notatile.bntx.zs',
        ]
    )

    assert maptiles.pick_variants(rf, TILES) == {
        ('S', '02', 3, 4): f'{TILES}S_03-04_02_T_A.bntx.zs',
        ('G', '01', 0, 0): f'{TILES}G_00-00_01.bntx.zs',
    }


def test_the_blueprint_variant_of_each_tile_is_the_one_with_no_tower_uncovered():
    rf = FakeRomfs(
        [f'{TILES}S_03-04_02_T_A.bntx.zs', f'{TILES}S_03-04_02_F_A.bntx.zs', f'{TILES}S_03-04_02_F_B.bntx.zs']
    )

    assert maptiles.pick_variants(rf, TILES, shown='F') == {('S', '02', 3, 4): f'{TILES}S_03-04_02_F_A.bntx.zs'}


def test_the_blueprint_of_the_surface_and_the_sky_is_drawn_beside_them(tmp_path: Path):
    rf = romfs(tmp_path / 'romfs', ['G_01-02_02_T.bntx.zs', 'G_01-02_02_F.bntx.zs', 'U_01-02_02.bntx.zs'])
    out = tmp_path / 'tiles'

    n = maptiles.build_tiles(rf, out, lods=('02',), workers=1)

    assert n == 3
    assert (out / 'blueprint' / 'surface' / '02' / '1-2.webp').is_file()
    assert not (out / 'blueprint' / 'depths').exists()
    assert json.loads((out / 'meta.json').read_text())['reveal'] == {}


def test_what_each_tower_uncovers_of_the_surface_and_the_sky_is_saved_with_the_tiles(tmp_path: Path):
    files = [f'{TILES}G_01-02_03_{letters}.bntx.zs' for letters in ('F', 'T')]
    files.append('UI/Map/MainFieldOpenMask/G_OpenMask_07.bntx.zs')
    rf = gamefiles.Romfs(game_romfs(tmp_path / 'romfs', {f: f.encode() for f in files}))
    out = tmp_path / 'tiles'

    maptiles.build_tiles(rf, out, lods=('02',), workers=1)

    assert json.loads((out / 'meta.json').read_text())['reveal'] == {'surface': ['Tower07'], 'sky': ['Tower07']}
    assert (out / 'reveal' / 'sky' / 'Tower07.png').is_file()


def test_tiles_are_drawn_per_layer_and_level_with_the_closest_cut_into_pieces(tmp_path: Path, decoded: list[bytes]):
    rf = romfs(tmp_path / 'romfs', ['U_01-02_00.bntx.zs', 'G_01-02_02.bntx.zs', 'S_00-00_04.bntx.zs'])
    out = tmp_path / 'tiles'

    n = maptiles.build_tiles(rf, out, workers=1)

    assert n == 3  # and the surface's blueprint
    assert decoded == [b'G_01-02_02.bntx.zs', b'G_01-02_02.bntx.zs', b'U_01-02_00.bntx.zs']  # the coarse levels first
    assert (out / 'surface' / '02' / '1-2.webp').is_file()
    pieces = sorted(p.name for p in (out / 'depths' / '00').iterdir())
    # piece (sx, sy) of tile (col, row) is named by its place in the grid of pieces: col * 4 + sx, row * 4 + sy
    assert pieces == sorted(f'{4 + sx}-{8 + sy}.webp' for sx in range(4) for sy in range(4))
    meta = json.loads((out / 'meta.json').read_text())
    assert meta['version'] == maptiles.TILES_VERSION
    assert meta['lods'] == list(maptiles.LODS)
    assert meta['pieces'] == {'02': 1, '01': 1, '00': 4}
    assert meta['layers'] == ['surface', 'sky', 'depths']


def test_tiles_already_drawn_are_kept(tmp_path: Path, decoded: list[bytes]):
    rf = romfs(tmp_path / 'romfs', ['G_01-02_02.bntx.zs'])
    maptiles.build_tiles(rf, tmp_path / 'tiles', workers=1)
    decoded.clear()

    maptiles.build_tiles(rf, tmp_path / 'tiles', workers=1)

    assert decoded == []


def test_tiles_drawn_by_older_tile_code_are_drawn_again(tmp_path: Path):
    (tmp_path / 'surface' / '02').mkdir(parents=True)
    (tmp_path / 'surface' / '02' / 'old.webp').write_bytes(b'')
    (tmp_path / 'meta.json').write_text(json.dumps({'version': maptiles.TILES_VERSION - 1}))

    maptiles.build_tiles(romfs(tmp_path / 'romfs', []), tmp_path)

    assert not (tmp_path / 'surface').exists()
