"""What both games' map tiles share: the grid, the pieces a close tile is cut into, and the meta.json the page
reads to lay them out."""

import json
from pathlib import Path

import pytest
from PIL import Image

from hyrule_progress.core import tiles


def red(path: Path) -> int:
    """The red of a picture's middle pixel."""
    pixel = Image.open(path).convert('RGB').getpixel((2, 2))
    assert isinstance(pixel, tuple)  # an RGB picture's pixels are (r, g, b)
    return pixel[0]


TILES = tiles.TileSet(version=3, lods=['02', '00'], pieces={'00': 2}, layers=['surface'])


def test_a_tile_cut_into_pieces_names_each_by_its_place_in_the_finer_grid():
    assert tiles.pieces(2, col=3, row=1) == [
        (0, 0, '6-2.webp'),
        (1, 0, '7-2.webp'),
        (0, 1, '6-3.webp'),
        (1, 1, '7-3.webp'),
    ]
    assert tiles.pieces(1, col=3, row=1) == [(0, 0, '3-1.webp')]


def test_a_tile_is_saved_whole_or_in_pieces(tmp_path: Path):
    img = Image.new('RGB', (8, 8), (90, 90, 90))
    img.paste((200, 0, 0), (4, 0, 8, 4))  # the top right quarter red

    tiles.save_pieces(img, [(i, j, tmp_path / name) for i, j, name in tiles.pieces(2, 0, 0)])
    tiles.save_pieces(img, [(0, 0, tmp_path / 'whole.webp')], method=2)

    assert Image.open(tmp_path / '1-0.webp').size == (4, 4)
    assert red(tmp_path / '1-0.webp') > 150
    assert red(tmp_path / '0-0.webp') < 150
    assert Image.open(tmp_path / 'whole.webp').size == (8, 8)
    assert not list(tmp_path.glob('*.part'))


def test_the_closest_level_is_saved_with_webps_quickest_effort(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    efforts: dict[str, int] = {}
    monkeypatch.setattr(
        tiles, 'save_pieces', lambda img, dests, method: efforts.setdefault(Path(dests[0][2]).parent.name, method)
    )
    img = Image.new('RGB', (8, 8))

    for lod in ('00', '02'):
        tiles.Tile('source', str(tmp_path / lod), lod, 0, 0).save(img)

    assert efforts == {'00': 0, '02': tiles.METHOD}


def test_the_meta_file_says_how_the_tiles_lie(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(tiles.time, 'time', lambda: 1700000000.5)

    tiles.write_meta(tmp_path, TILES)

    assert json.loads((tmp_path / 'meta.json').read_text()) == {
        'version': 3,
        'built': 1700000000,
        'source': 'game',
        'format': 'webp',
        'lods': ['02', '00'],
        'pieces': {'02': 1, '00': 2},
        'cols': 12,
        'rows': 10,
        'tile_world': 1000,
        'origin': [-6000, -5000],
        'layers': ['surface'],
        'reveal': {},
    }


def test_the_meta_file_names_the_masks_of_what_each_tower_uncovers(tmp_path: Path):
    tiles.write_meta(tmp_path, tiles.TileSet(3, ['02'], {}, ['surface'], reveal={'surface': ['Tower01']}))

    assert json.loads((tmp_path / 'meta.json').read_text())['reveal'] == {'surface': ['Tower01']}


def test_what_each_tower_uncovers_is_saved_as_a_mask_of_the_whole_layer(tmp_path: Path):
    masks = {'Tower02': Image.new('L', (12, 10), 255), 'Tower01': Image.new('L', (12, 10))}

    names = tiles.save_regions(tmp_path, 'sky', masks)

    assert names == ['Tower01', 'Tower02']
    saved = Image.open(tmp_path / 'reveal' / 'sky' / 'Tower02.png')
    assert (saved.mode, saved.size, saved.getpixel((5, 5))) == ('L', (12, 10), 255)


def test_tiles_drawn_by_older_tile_code_are_cleared(tmp_path: Path):
    (tmp_path / 'surface').mkdir()
    (tmp_path / 'meta.json').write_text('{"version": 2}')

    tiles.clear_old(tmp_path, TILES.version)

    assert tmp_path.is_dir()
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize('meta', ['{"version": 3}', 'cut short', None])
def test_tiles_of_this_version_or_without_a_meta_file_are_kept(tmp_path: Path, meta: str | None):
    (tmp_path / 'surface').mkdir()
    if meta is not None:
        (tmp_path / 'meta.json').write_text(meta)

    tiles.clear_old(tmp_path, TILES.version)

    assert (tmp_path / 'surface').is_dir()
