"""Drawing map icons from the games' pictures: cropped to the glyph, outlined, tinted or cut to a circle, then
written with a meta.json listing them. Made-up pictures."""

import json
from pathlib import Path

import pytest
from PIL import Image
from texture_files import Texture, bntx, swizzle

from hyrule_progress.core import icons

BC4 = 0x1D
GOLD = (236, 196, 72)


def glyph(size: int = 40, box: tuple[int, int, int, int] = (10, 10, 20, 30)) -> Image.Image:
    """A white shape on a clear picture."""
    img = Image.new('RGBA', (size, size))
    img.paste((255, 255, 255, 255), box)
    return img


def test_a_one_channel_mask_becomes_white_with_its_coverage_as_alpha():
    # one BC4 block, 4 x 4: both red endpoints 0x80 and every pixel on the first, so half covered
    data = bntx([Texture('Mask', BC4, 4, 4, swizzle(b'\x80\x80' + bytes(6), 1, 1, 8))])

    img = icons.image(data, data.find(b'BRTI'))

    assert img.size == (4, 4)
    assert img.getpixel((0, 0))[:3] == (255, 255, 255)
    assert img.getpixel((0, 0))[3] == 128


def test_a_colour_picture_keeps_its_colours():
    data = bntx([Texture('Icon', 0x0B, 1, 1, swizzle(bytes([10, 20, 30, 255]), 1, 1, 4))])

    assert icons.image(data, data.find(b'BRTI')).getpixel((0, 0)) == (10, 20, 30, 255)


def test_a_glyph_is_cropped_and_scaled_to_fill_the_box():
    img = icons.fit(glyph(), 60)

    assert img.size == (icons.SIZE, icons.SIZE)
    left, top, right, bottom = img.getchannel('A').point(lambda v: 255 if v > 100 else 0).getbbox()
    assert bottom - top == pytest.approx(60 * 20 / 24, abs=2)  # the glyph, with its 2 px edge, is 60 px high
    assert (left + right) // 2 == pytest.approx(icons.SIZE // 2, abs=1)


def test_a_clear_picture_is_scaled_whole():
    assert icons.fit(Image.new('RGBA', (10, 20)), 48).getbbox() is None


def test_an_outline_darkens_round_the_glyph():
    img = icons.with_outline(glyph())

    assert img.getpixel((15, 20)) == (255, 255, 255, 255)
    r, g, b, a = img.getpixel((9, 20))
    assert (r, g, b) == (20, 16, 10)
    assert a > 0


def test_a_mask_is_filled_with_its_colour():
    assert icons.tint(glyph(), GOLD).getpixel((15, 20)) == (*GOLD, 255)


def test_a_photo_is_cut_to_a_framed_circle():
    img = icons.photo(Image.new('RGBA', (60, 40), (200, 0, 0, 255)))

    assert img.size == (icons.SIZE, icons.SIZE)
    assert img.getpixel((icons.SIZE // 2, icons.SIZE // 2)) == (200, 0, 0, 255)
    assert img.getpixel((0, 0))[3] == 0
    assert img.getpixel((icons.SIZE // 2, 0)) == (20, 16, 10, 255)


def test_a_glyph_icon_is_tinted_only_when_it_is_a_mask():
    assert icons.glyph_icon(glyph(), 'mask', GOLD).getpixel((icons.SIZE // 2, icons.SIZE // 2)) == (*GOLD, 255)
    assert icons.glyph_icon(glyph(), 'ui', None).getpixel((icons.SIZE // 2, icons.SIZE // 2)) == (255, 255, 255, 255)


def test_every_icon_that_draws_is_written_with_a_list_of_them(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def draw(kind, src, colour):
        if src == 'Missing':
            raise KeyError(src)
        return Image.new('RGBA', (icons.SIZE, icons.SIZE), colour)

    recipes = {'korok': ('mask', 'Leaf', GOLD), 'gone': ('photo', 'Missing', None)}
    logged: list[str] = []

    monkeypatch.setattr(icons.time, 'time', lambda: 1234.5)

    written = icons.save_all(icons.IconSet(recipes, draw, version=7), tmp_path, log=logged.append)

    assert written == ['korok']
    assert Image.open(tmp_path / 'korok.png').getpixel((0, 0)) == (*GOLD, 255)
    assert json.loads((tmp_path / 'meta.json').read_text()) == {'version': 7, 'icons': ['korok'], 'built': 1234}
    assert logged == ["icon gone: KeyError: 'Missing'", f'1 game icons -> {tmp_path}']
