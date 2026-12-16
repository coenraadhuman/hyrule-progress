"""Tears of the Kingdom's map tiles: which of the game's tile variants is drawn, and where each tile goes."""

import json
from pathlib import Path

import pytest

from hyrule_progress.games.totk import maptiles

TILES = 'UI/Map/MainField/'
PX = 8  # the made-up tiles' size


class FakeRomfs:
    """The map tiles a romfs has: their paths, and a stand-in for decoding each."""

    def __init__(self, paths: list[str]):
        self.paths = paths
        self.read_paths: list[str] = []

    def find(self, prefix: str, suffix: str = '') -> list[str]:
        return sorted(p for p in self.paths if p.startswith(prefix) and p.endswith(suffix))

    def read(self, path: str) -> bytes:
        self.read_paths.append(path)
        return path.encode()


@pytest.fixture(autouse=True)
def plain_tiles(monkeypatch: pytest.MonkeyPatch):
    """Every tile decodes to a small grey picture."""
    monkeypatch.setattr(maptiles, 'decode_bntx', lambda data: (PX, PX, bytes([90, 90, 90, 255]) * PX * PX))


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


def test_tiles_are_drawn_per_layer_and_level_with_the_closest_cut_into_pieces(tmp_path: Path):
    rf = FakeRomfs([f'{TILES}G_01-02_02.bntx.zs', f'{TILES}U_01-02_00.bntx.zs', f'{TILES}S_00-00_04.bntx.zs'])
    seen: list[str] = []

    n = maptiles.build_tiles(rf, tmp_path, progress=lambda f, m: seen.append(m))

    assert n == 2
    assert (tmp_path / 'surface' / '02' / '1-2.webp').is_file()
    pieces = sorted(p.name for p in (tmp_path / 'depths' / '00').iterdir())
    # piece (sx, sy) of tile (col, row) is named by its place in the grid of pieces: col * 4 + sx, row * 4 + sy
    assert pieces == sorted(f'{4 + sx}-{8 + sy}.webp' for sx in range(4) for sy in range(4))
    assert seen[-1] == 'Drawing the depths map… 2/2'
    meta = json.loads((tmp_path / 'meta.json').read_text())
    assert meta['version'] == maptiles.TILES_VERSION
    assert meta['lods'] == list(maptiles.LODS)
    assert meta['pieces'] == {'02': 1, '01': 1, '00': 4}
    assert meta['layers'] == ['surface', 'sky', 'depths']


def test_tiles_already_drawn_are_kept(tmp_path: Path):
    rf = FakeRomfs([f'{TILES}G_01-02_02.bntx.zs'])
    maptiles.build_tiles(rf, tmp_path)
    rf.read_paths.clear()

    maptiles.build_tiles(rf, tmp_path)

    assert rf.read_paths == []


def test_tiles_drawn_by_older_tile_code_are_drawn_again(tmp_path: Path):
    (tmp_path / 'surface' / '02').mkdir(parents=True)
    (tmp_path / 'surface' / '02' / 'old.webp').write_bytes(b'')
    (tmp_path / 'meta.json').write_text(json.dumps({'version': maptiles.TILES_VERSION - 1}))

    maptiles.build_tiles(FakeRomfs([]), tmp_path)

    assert not (tmp_path / 'surface').exists()
