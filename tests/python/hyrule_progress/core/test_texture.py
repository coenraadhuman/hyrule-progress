"""Decoding Switch textures: the block-linear layout, BNTX files and the pixel formats the games' maps,
icons and pictures use. Made-up textures, laid out as the games' are."""

import pytest
from texture_files import Texture, address, bntx, swizzle

from hyrule_progress.core import texture

BC1, ASTC_4X4, RGBA, UNKNOWN = 0x1A, 0x2D, 0x0B, 0x07
WHITE_BC1 = b'\xff\xff\x00\x00' + bytes(4)  # colour 0 white, every pixel colour 0


@pytest.mark.parametrize(
    ('x', 'y', 'gobs_wide', 'block_height', 'at'),
    [
        (5, 0, 1, 1, 5),  # in a GOB: 16 bytes in a row,
        (0, 1, 1, 1, 16),  # the next row after them,
        (16, 0, 1, 1, 32),  # the next 16 bytes after two rows,
        (0, 2, 1, 1, 64),  # rows 2 and 3 after 64 bytes,
        (32, 0, 1, 1, 256),  # and the right half after the left: 512 bytes in all
        (64, 0, 2, 1, 512),  # the next GOB to the right,
        (0, 8, 2, 1, 1024),  # below: after the whole row of GOBs
        (0, 8, 2, 2, 512),  # two GOBs high: the GOB below comes next,
        (64, 0, 2, 2, 1024),  # the one to the right after both
    ],
)
def test_the_made_up_layout_puts_bytes_where_the_switch_does(x, y, gobs_wide, block_height, at):
    assert address(x, y, gobs_wide, block_height) == at


@pytest.mark.parametrize(
    ('width_blocks', 'height_blocks', 'bpp', 'block_height_log2'),
    [
        (8, 20, 16, 1),  # whole 16-byte runs, two GOBs high
        (3, 9, 4, 0),  # 12-byte rows: each row ends in a short run
        (20, 3, 8, 2),  # three GOBs wide
    ],
)
def test_the_block_linear_layout_becomes_rows_of_blocks(width_blocks, height_blocks, bpp, block_height_log2):
    linear = bytes(i % 251 for i in range(width_blocks * height_blocks * bpp))
    stored = swizzle(linear, width_blocks, height_blocks, bpp, block_height_log2)

    assert texture.deswizzle(stored, width_blocks, height_blocks, bpp, block_height_log2) == linear


def test_a_bntx_lists_its_textures_by_name():
    data = bntx([Texture('MapTex', BC1, 4, 4, WHITE_BC1), Texture('Icon', RGBA, 1, 1, b'\1\2\3\4')])

    assert [name for name, _ in texture.textures(data)] == ['MapTex', 'Icon']


def test_a_bc1_texture_decodes_to_bgra():
    data = bntx([Texture('White', BC1, 4, 4, swizzle(WHITE_BC1, 1, 1, 8))])

    assert texture.decode_texture(data, data.find(b'BRTI')) == (4, 4, b'\xff' * 64, BC1)


def test_an_uncompressed_texture_swaps_its_red_and_blue():
    pixels = bytes([10, 20, 30, 40, 50, 60, 70, 80])
    data = bntx([Texture('Icon', RGBA, 2, 1, swizzle(pixels, 2, 1, 4))], relative=True)

    w, h, bgra, kind = texture.decode_texture(data, data.find(b'BRTI'))

    assert (w, h, bgra, kind) == (2, 1, bytes([30, 20, 10, 40, 70, 60, 50, 80]), RGBA)


def test_an_astc_texture_decodes_to_its_size():
    data = bntx([Texture('Tile', ASTC_4X4, 4, 4, swizzle(bytes(16), 1, 1, 16))])

    w, h, bgra, kind = texture.decode_texture(data, data.find(b'BRTI'))

    assert (w, h, len(bgra), kind) == (4, 4, 4 * 4 * 4, ASTC_4X4)


def test_an_unknown_format_is_refused():
    data = bntx([Texture('Odd', UNKNOWN, 4, 4, bytes(16))])

    with pytest.raises(ValueError, match='unsupported texture format 0x0701'):
        texture.decode_texture(data, data.find(b'BRTI'))


def test_the_first_texture_of_a_bntx_comes_as_an_rgba_picture():
    data = bntx([Texture('Icon', RGBA, 1, 1, swizzle(b'\1\2\3\4', 1, 1, 4))])

    img = texture.decode_bntx(data)

    assert (img.mode, img.size, img.tobytes()) == ('RGBA', (1, 1), b'\1\2\3\4')


def test_a_bntx_comes_as_rgb_when_its_alpha_is_not_needed():
    data = bntx([Texture('Icon', RGBA, 1, 1, swizzle(b'\1\2\3\4', 1, 1, 4))])

    img = texture.decode_bntx(data, 'RGB')

    assert (img.mode, img.tobytes()) == ('RGB', b'\1\2\3')


def test_a_bntx_without_a_texture_is_refused():
    with pytest.raises(ValueError, match='no BRTI texture'):
        texture.decode_bntx(b'BNTX' + bytes(28))
