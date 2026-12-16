"""Made-up Switch textures, written the way the games lay them out: BNTX files with BRTI textures in the Tegra X1
block-linear layout. Small, and nothing from the games themselves."""

import struct
from dataclasses import dataclass

GOB_BYTES, GOB_WIDTH, GOB_ROWS = 512, 64, 8  # a Tegra X1 GOB: 64 bytes x 8 rows


def swizzle(linear: bytes, width_blocks: int, height_blocks: int, bpp: int, block_height_log2: int = 0) -> bytes:
    """Linear blocks -> the Switch's block-linear layout, one byte at a time by the plain address formula."""
    block_height = 1 << block_height_log2
    row_bytes = width_blocks * bpp
    gobs_wide = -(-row_bytes // GOB_WIDTH)
    gob_blocks = -(-height_blocks // (GOB_ROWS * block_height))
    out = bytearray(gobs_wide * gob_blocks * block_height * GOB_BYTES)
    for y in range(height_blocks):
        y_base = (
            (y // (8 * block_height)) * 512 * block_height * gobs_wide
            + (y % (8 * block_height) // 8) * 512
            + ((y % 8) // 2) * 64
            + (y % 2) * 16
        )
        for xb in range(row_bytes):
            at = y_base + (xb // 64) * 512 * block_height + ((xb % 64) // 32) * 256 + ((xb % 32) // 16) * 32 + xb % 16
            out[at] = linear[y * row_bytes + xb]
    return bytes(out)


@dataclass(frozen=True)
class Texture:
    """One BRTI texture: its format kind (0x1A BC1, 0x2D ASTC 4x4, 0x0B RGBA, ...) and first mip level as stored."""

    name: str
    kind: int
    width: int
    height: int
    data: bytes
    layout: int = 0  # log2 of the block height in GOBs


BRTI_AT, BRTI_STRIDE = 0x20, 0x100  # each BRTI header, its name (+0x80) and its mip pointer (+0xC0)


def bntx(textures: list[Texture], relative: bool = False) -> bytes:
    """A BNTX file; `relative` writes the mip offsets from the BRTD data, as a BNTX inside BFRES has them."""
    data_at = BRTI_AT + BRTI_STRIDE * len(textures)
    out = bytearray(b'BNTX'.ljust(BRTI_AT, b'\0'))
    images = b'BRTD' + bytes(12) if relative else b''
    for i, t in enumerate(textures):
        at = BRTI_AT + BRTI_STRIDE * i
        mip0 = len(images) - 0x10 if relative else data_at + len(images)
        brti = bytearray(b'BRTI'.ljust(0x80, b'\0'))
        struct.pack_into('<I', brti, 0x1C, t.kind << 8 | 1)
        struct.pack_into('<II', brti, 0x24, t.width, t.height)
        struct.pack_into('<I', brti, 0x34, t.layout)
        struct.pack_into('<I', brti, 0x50, len(t.data))
        struct.pack_into('<Q', brti, 0x60, at + 0x80)
        struct.pack_into('<Q', brti, 0x70, at + 0xC0)
        name = struct.pack('<H', len(t.name)) + t.name.encode()
        out += brti + name.ljust(0x40, b'\0') + struct.pack('<Q', mip0).ljust(0x40, b'\0')
        images += t.data
    return bytes(out + images)
