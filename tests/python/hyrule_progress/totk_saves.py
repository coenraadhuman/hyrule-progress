"""Made-up Tears of the Kingdom saves: a progress.sav laid out as the game writes one, from a few values.

A progress.sav starts with a header (magic, version id), then a table of (u32 hash, u32 value) pairs from 0x28 that
ends at the MetaData.SaveTypeHash entry, whose value is the offset of a u64 GUID list ending in 0. Array and vector
values (the inventory, Link's position) are offsets of data after that."""

import struct
from pathlib import Path

from hyrule_progress.games.totk.savefile import HEADER_MAGIC, SAVE_TYPE_HASH, TABLE_START

VERSION_ID = 0x2A


def progress_sav(
    path: Path, values: dict[int, int], guids: tuple[int, ...] = (), blobs: dict[int, bytes] | None = None
) -> Path:
    """Write a progress.sav with `values` in its table, `guids` in its GUID list, and each of `blobs` after them
    (the table holds the blob's offset under its hash)."""
    blobs = blobs or {}
    entries = len(values) + len(blobs) + 1  # + the SaveTypeHash entry that ends the table
    guid_at = TABLE_START + entries * 8
    blob_at = guid_at + (len(guids) + 1) * 8
    offsets, tail = {}, b''
    for h, blob in blobs.items():
        offsets[h] = blob_at + len(tail)
        tail += blob
    table = b''.join(struct.pack('<II', h, v) for h, v in {**values, **offsets}.items())
    head = struct.pack('<II', HEADER_MAGIC, VERSION_ID).ljust(TABLE_START, b'\0')
    guid_list = b''.join(struct.pack('<Q', g) for g in (*guids, 0))
    path.write_bytes(head + table + struct.pack('<II', SAVE_TYPE_HASH, guid_at) + guid_list + tail)
    return path


def names(*items: str) -> bytes:
    """An array of 64-byte names (the inventory's Pouch.*.Content.Name)."""
    return struct.pack('<I', len(items)) + b''.join(i.encode().ljust(64, b'\0') for i in items)


def numbers(*items: int) -> bytes:
    return struct.pack('<I', len(items)) + b''.join(struct.pack('<i', i) for i in items)


def vector(x: float, y: float, z: float) -> bytes:
    return struct.pack('<3f', x, y, z)
