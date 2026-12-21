"""Breath of the Wild's map tiles: which of the game's tile files are drawn, and where each tile goes."""

import json
from pathlib import Path

import pytest
from botw_romfs import extracted

from hyrule_progress.core.tiles import Tile
from hyrule_progress.games.botw import maptiles
from hyrule_progress.games.botw.gamefiles import Romfs

MAPTEX = 'romfs/UI/MapTex/MainField/'
PX = 8  # the made-up tiles' size


@pytest.fixture(autouse=True)
def decoded(monkeypatch: pytest.MonkeyPatch) -> list[bytes]:
    """Every tile with a texture decodes to a small grey picture; the tiles decoded."""
    seen: list[bytes] = []

    def decode(data: bytes, at: int) -> tuple[int, int, bytes, None]:
        seen.append(data)
        return PX, PX, bytes([90, 90, 90, 0]) * PX * PX, None

    monkeypatch.setattr(maptiles, 'decode_texture', decode)
    return seen


def romfs(folder: Path, names: list[str]) -> Romfs:
    """Made-up game files with these tile files (a texture each)."""
    return Romfs(extracted(folder, {f'{MAPTEX}{n}.sbmaptex': f'BRTI {n}'.encode() for n in names}))


def test_the_tiles_are_drawn_the_coarse_levels_first(tmp_path: Path, decoded: list[bytes]):
    rf = romfs(tmp_path / 'extracted', ['MapTex_A-2', 'MapTex2_Z-0', 'MapTex2_Z-0_0', 'MapTex3_B-1'])
    out = tmp_path / 'tiles'

    n = maptiles.build_tiles(rf, out, workers=1)

    assert n == 3
    assert decoded == [b'BRTI MapTex2_Z-0', b'BRTI MapTex2_Z-0_0', b'BRTI MapTex_A-2']
    assert (out / 'surface' / '02' / '0-0.webp').is_file()
    pieces = sorted(p.name for p in (out / 'surface' / '00').iterdir())
    assert pieces == sorted(f'{4 + sx}-{8 + sy}.webp' for sx in range(4) for sy in range(4))
    meta = json.loads((out / 'meta.json').read_text())
    assert (meta['version'], meta['pieces'], meta['layers']) == (
        maptiles.TILES_VERSION,
        {'02': 1, '01': 1, '00': 4},
        ['surface'],
    )


def test_the_blueprint_tiles_are_drawn_beside_them(tmp_path: Path, decoded: list[bytes]):
    rf = romfs(tmp_path / 'extracted', ['MapTex2_Z-0', 'MapTex2_Z-0_0'])
    out = tmp_path / 'tiles'

    n = maptiles.build_tiles(rf, out, workers=1)

    assert n == 2
    assert (out / 'blueprint' / 'surface' / '02' / '0-0.webp').is_file()
    assert json.loads((out / 'meta.json').read_text())['reveal'] == {}


def test_what_each_tower_uncovers_is_saved_with_the_tiles(tmp_path: Path):
    rf = romfs(tmp_path / 'extracted', ['MapTex2_A-0', 'MapTex2_A-0_0', 'MapTex2_A-0_2', 'MapTex2_A-0_4'])
    out = tmp_path / 'tiles'

    maptiles.build_tiles(rf, out, lods=('02',), workers=1)

    assert json.loads((out / 'meta.json').read_text())['reveal'] == {'surface': ['Tower02', 'Tower03']}
    assert (out / 'reveal' / 'surface' / 'Tower03.png').is_file()


def test_a_tile_file_without_a_texture_is_an_error(tmp_path: Path):
    (tmp_path / 'Map.sbmaptex').write_bytes(b'nothing here')

    with pytest.raises(ValueError, match='no BRTI texture'):
        maptiles.draw_tile(Tile(str(tmp_path / 'Map.sbmaptex'), str(tmp_path), '02', 0, 0))
