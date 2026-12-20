"""The outfit list's pictures, as both games write them: each piece's inventory picture as a small WebP, from where its
game keeps it, the pieces without one left as they are."""

from pathlib import Path

from PIL import Image

from hyrule_progress.core import outfiticons
from hyrule_progress.core.outfiticons import Pictures

FILES = {'pics/Hood': (200, 100), 'pics/Boots': (40, 40), 'pics/Cape': None}  # None: a file that can't be read


def path(actor: str) -> str | None:
    return f'pics/{actor}' if f'pics/{actor}' in FILES else None


def read(file: str) -> Image.Image:
    size = FILES[file]
    if size is None:
        raise ValueError('unsupported texture format 0x0000')
    return Image.new('RGBA', size, (200, 30, 30, 255))


PICTURES = Pictures(path, read)


def test_each_piece_gets_its_picture_as_a_small_webp(tmp_path: Path):
    pieces = [{'id': 'Hood'}, {'id': 'Boots'}, {'id': 'Gloves'}]
    lines: list[str] = []

    outfiticons.write(PICTURES, pieces, tmp_path / 'outfiticons', lines.append)

    hood = Image.open(tmp_path / 'outfiticons' / 'Hood.webp')
    assert (hood.format, hood.size) == ('WEBP', (outfiticons.SIZE, outfiticons.SIZE // 2))
    assert Image.open(tmp_path / 'outfiticons' / 'Boots.webp').size == (40, 40)  # small ones stay as they are
    assert [p.get('icon') for p in pieces] == [True, True, None]
    assert lines == [f'outfits: 2 icons -> {tmp_path / "outfiticons"}']


def test_a_piece_shows_the_picture_of_the_actor_it_names_else_its_own(tmp_path: Path):
    pieces = [{'id': 'Gloves', 'iconActor': 'Hood'}, {'id': 'Boots', 'iconActor': 'Sandals'}]

    outfiticons.write(PICTURES, pieces, tmp_path, lambda line: None)

    assert sorted(p.name for p in tmp_path.iterdir()) == ['Boots.webp', 'Gloves.webp']


def test_a_picture_that_cant_be_read_is_left_out_and_said(tmp_path: Path):
    pieces = [{'id': 'Cape'}, {'id': 'Boots', 'iconActor': 'Cape'}]
    lines: list[str] = []

    outfiticons.write(PICTURES, pieces, tmp_path, lines.append)

    assert [p.get('icon') for p in pieces] == [None, True]  # Boots: its own picture after the one it names
    assert lines[:2] == ['outfits: no icon for Cape: ValueError: unsupported texture format 0x0000'] * 2
    assert lines[-1] == f'outfits: 1 icons -> {tmp_path}'
