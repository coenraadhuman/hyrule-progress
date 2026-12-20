"""Made-up Breath of the Wild saves: a game_data.sav laid out as the game writes one, from a few values.

A game_data.sav is u32 version id, u32 0xFFFFFFFF, u32 1, then (u32 hash, u32 value) pairs sorted by hash; a vector,
string or array is several pairs with the same hash in a row. The hash is the CRC32 of the flag name. A real save
has thousands of flags: `game_data_sav` pads it with made-up ones."""

import struct
import zlib
from collections.abc import Mapping
from pathlib import Path

VERSION_ID = 0x471B
FILLER = 1200  # flags a save has besides the ones a test sets (the reader takes fewer than 1000 as cut short)


def crc(name: str) -> int:
    return zlib.crc32(name.encode())


def game_data_sav(path: Path, values: Mapping[str, int | list[int]], filler: int = FILLER) -> Path:
    """Write a game_data.sav with each of `values` (flag name: value, or the u32s of a vector, string or array)."""
    pairs = [(crc(f'Filler_{i}'), 0) for i in range(filler)]
    for name, value in values.items():
        pairs += [(crc(name), v) for v in (value if isinstance(value, list) else [value])]
    pairs.sort(key=lambda p: p[0])
    body = b''.join(struct.pack('<II', h, v) for h, v in pairs)
    path.write_bytes(struct.pack('<III', VERSION_ID, 0xFFFFFFFF, 1) + body)
    return path


def words(data: bytes) -> list[int]:
    """Bytes as the u32s the save keeps them in (zero-padded to a whole u32)."""
    data += b'\0' * (-len(data) % 4)
    return list(struct.unpack(f'<{len(data) // 4}I', data))


def string(text: str, size: int = 64) -> list[int]:
    return words(text.encode().ljust(size, b'\0'))


def names(*items: str) -> list[int]:
    """An array of 64-byte names (the inventory's PorchItem)."""
    return [w for i in items for w in string(i)]


def vector(x: float, y: float, z: float) -> list[int]:
    return words(struct.pack('<3f', x, y, z))
