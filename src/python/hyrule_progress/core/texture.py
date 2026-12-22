"""Switch textures: BNTX files (alone or inside BFRES) in the Tegra X1 block-linear layout, decoded to pixels."""

import array
import functools
import struct

import texture2ddecoder
from PIL import Image

ASTC_BLOCKS = {
    0x2D: (4, 4),
    0x2E: (5, 4),
    0x2F: (5, 5),
    0x30: (6, 5),
    0x31: (6, 6),
    0x32: (8, 5),
    0x33: (8, 6),
    0x34: (8, 8),
    0x35: (10, 5),
    0x36: (10, 6),
    0x37: (10, 8),
    0x38: (10, 10),
    0x39: (12, 10),
    0x3A: (12, 12),
}


def _div_up(a, b):
    return (a + b - 1) // b


@functools.lru_cache(maxsize=4)
def _gob_runs(width_blocks, height_blocks, bpp, block_height_log2):
    """Where each 16-byte run of the linear image starts in the block-linear data, row by row.

    In a GOB (64 bytes x 8 rows, 512 bytes) each row's 64 bytes are four runs of 16 contiguous bytes, so the
    image can be copied 16 bytes at a time instead of one block at a time (all block sizes here divide 16).
    """
    block_height = 1 << block_height_log2
    gobs_wide = _div_up(width_blocks * bpp, 64)
    row_bytes = width_blocks * bpp
    x_offsets = [
        (xb // 64) * 512 * block_height + ((xb % 64) // 32) * 256 + ((xb % 32) // 16) * 32
        for xb in range(0, row_bytes, 16)
    ]
    tail = row_bytes % 16 or 16  # the last run of a row can be shorter (e.g. 75 BC1 blocks = 600 bytes)
    starts = []
    for y in range(height_blocks):
        y_base = (
            (y // (8 * block_height)) * 512 * block_height * gobs_wide
            + (y % (8 * block_height) // 8) * 512
            + ((y % 8) // 2) * 64
            + (y % 2) * 16
        )
        starts.extend(y_base + x for x in x_offsets)
    return array.array('q', starts), len(x_offsets), tail


def deswizzle(data, width_blocks, height_blocks, bpp, block_height_log2):
    """Tegra X1 block-linear -> linear, in units of compressed blocks of `bpp` bytes."""
    starts, per_row, tail = _gob_runs(width_blocks, height_blocks, bpp, block_height_log2)
    mv = memoryview(data)
    if tail == 16:
        return b''.join([mv[a : a + 16] for a in starts])
    last = per_row - 1
    return b''.join([mv[a : a + (tail if i % per_row == last else 16)] for i, a in enumerate(starts)])


# Block-compressed formats besides ASTC: kind -> (bytes per 4x4 block, decoder)
BC_FORMATS = {
    0x1A: (8, 'decode_bc1'),
    0x1C: (16, 'decode_bc3'),
    0x1D: (8, 'decode_bc4'),
    0x1E: (16, 'decode_bc5'),
    0x20: (16, 'decode_bc7'),
}


def textures(data):
    """Every texture in a BNTX file: [(name, BRTI offset)]."""
    out, i = [], data.find(b'BRTI')
    while i >= 0:
        name_at = struct.unpack_from('<Q', data, i + 0x60)[0]
        n = struct.unpack_from('<H', data, name_at)[0]
        out.append((data[name_at + 2 : name_at + 2 + n].decode('utf-8', 'replace'), i))
        i = data.find(b'BRTI', i + 4)
    return out


def decode_texture(data, i):
    """Decode the BRTI texture at offset i (first mip level) -> (width, height, BGRA bytes, kind)."""
    fmt = struct.unpack_from('<I', data, i + 0x1C)[0]
    width, height = struct.unpack_from('<II', data, i + 0x24)
    layout = struct.unpack_from('<I', data, i + 0x34)[0]
    image_size = struct.unpack_from('<I', data, i + 0x50)[0]
    ptrs = struct.unpack_from('<Q', data, i + 0x70)[0]
    mip0 = struct.unpack_from('<Q', data, ptrs)[0]
    brtd = data.find(b'BRTD')
    if brtd >= 0 and mip0 < brtd:  # not relocated (BNTX inside BFRES): relative to the BRTD data
        mip0 += brtd + 0x10
    kind = fmt >> 8
    if kind in ASTC_BLOCKS:
        bw, bh = ASTC_BLOCKS[kind]
        bpp = 16

        def decode(raw):
            return texture2ddecoder.decode_astc(raw, width, height, bw, bh)
    elif kind in BC_FORMATS:
        bw = bh = 4
        bpp, fn = BC_FORMATS[kind]

        def decode(raw):
            return getattr(texture2ddecoder, fn)(raw, width, height)
    elif kind == 0x0B:  # R8G8B8A8, uncompressed (the inventory icons, UI/StockItem/*.sbitemico)
        bw = bh = 1
        bpp = 4

        def decode(raw):
            bgra = bytearray(raw)
            bgra[0::4], bgra[2::4] = raw[2::4], raw[0::4]
            return bytes(bgra)
    else:
        raise ValueError(f'unsupported texture format 0x{fmt:04x}')
    raw = deswizzle(data[mip0 : mip0 + image_size], _div_up(width, bw), _div_up(height, bh), bpp, layout & 7)
    return width, height, decode(raw), kind


# The decoders give BGRA: Pillow reads it as either mode itself, quicker than swapping the bytes here.
FROM_BGRA = {'RGBA': 'BGRA', 'RGB': 'BGRX'}


def decode_bntx(data, mode='RGBA'):
    """First texture of a BNTX file as a picture: RGBA, or RGB without the alpha."""
    i = data.find(b'BRTI')
    if i < 0:
        raise ValueError('no BRTI texture')
    width, height, bgra, _ = decode_texture(data, i)
    return Image.frombytes(mode, (width, height), bgra, 'raw', FROM_BGRA[mode])
