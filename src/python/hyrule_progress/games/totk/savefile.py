"""Read a Tears of the Kingdom progress.sav and work out which map objects are done.

The save starts with a header (magic, version id, where the table ends), then a table of (u32 hash, u32 value)
pairs from offset 0x28. Its last entry, the save type's (MetaData.SaveTypeHash), holds the offset of a u64 GUID array
(ends with 0).
Which of these completes which map object is in `completion.py`.
"""

import struct
from pathlib import Path

from ...core import progress
from .completion import Flags
from .gamehash import mmh3

HEADER_MAGIC = 0x01020304
TABLE_START = 0x28
TABLE_END_AT = 0x08  # header: the offset where the hash table ends
ENTRY = 8
# the one save value the game files don't name (GameDataList has only its hash): see docs/totk.md
PLAYTIME_HASH = 0xE573F564


class SaveError(Exception):
    pass


ARMOR_NAMES = mmh3('Pouch.Armor.Content.Name')
MATERIAL_NAMES = mmh3('Pouch.Material.Content.Name')
MATERIAL_COUNTS = mmh3('Pouch.Material.Content.StockNum')


def _array(buf, table, h, item, size):
    """An array value: the table holds the offset of a u32 count followed by the items."""
    off = table.get(h)
    if off is None or not 0 < off <= len(buf) - 4:
        return []
    n = struct.unpack_from('<I', buf, off)[0]
    if off + 4 + n * size > len(buf):
        return []
    return [item(buf, off + 4 + i * size) for i in range(n)]


def _string64(buf, off):
    return buf[off : off + 64].split(b'\0', 1)[0].decode('utf-8', 'replace')


def parse_outfits(path, outfits):
    """({piece id: [best level ever had (-1: never), best level in the inventory now (-1: not carried)]},
    {material actor: count in the inventory}).

    Each upgrade level is its own actor with its own IsGet.<actor> flag (set when Link first gets it, kept when
    sold); the inventory is Pouch.Armor / Pouch.Material (64-byte names, and counts for materials).
    """
    buf = Path(path).read_bytes()
    table, _ = read_table(buf)
    carried = set(_array(buf, table, ARMOR_NAMES, _string64, 64))
    names = _array(buf, table, MATERIAL_NAMES, _string64, 64)
    counts = _array(buf, table, MATERIAL_COUNTS, lambda b, o: struct.unpack_from('<i', b, o)[0], 4)
    mats = {}
    for n, c in zip(names, counts, strict=False):  # a torn save may have fewer counts
        if n and c > 0:
            mats[n] = mats.get(n, 0) + c
    return progress.outfit_levels(outfits, lambda flag: bool(table.get(flag)), carried), mats


def _table_end(buf):
    """Where the hash table ends, as the header says (the offset after the save type's entry)."""
    if len(buf) < TABLE_START + ENTRY or struct.unpack_from('<I', buf, 0)[0] != HEADER_MAGIC:
        raise SaveError('not a TotK progress.sav (bad header)')
    end = struct.unpack_from('<I', buf, TABLE_END_AT)[0]
    if not TABLE_START < end <= len(buf):
        raise SaveError('the hash table ends outside the save')
    return end


def read_table(buf):
    """Return ({hash: value}, guid_array_offset). The first entry of a hash wins."""
    end = _table_end(buf) - ENTRY
    table = {}
    for off in range(TABLE_START, end, ENTRY):
        h, v = struct.unpack_from('<II', buf, off)
        table.setdefault(h, v)
    return table, struct.unpack_from('<I', buf, end + 4)[0]


def read_guids(buf, offset):
    guids = set()
    if not 0 < offset < len(buf):
        return guids
    for off in range(offset, len(buf) - 7, 8):
        g = struct.unpack_from('<Q', buf, off)[0]
        if g == 0:
            break
        guids.add(g)
    return guids


SAVE_POS_HASH = mmh3('PlayerStatus.SavePos')


def player_position(buf, table):
    """Where Link was when the game saved: Vector3 `PlayerStatus.SavePos` (the table value is the offset
    of three floats). None when the save doesn't have it."""
    off = table.get(SAVE_POS_HASH)
    if off is None or not 0 < off <= len(buf) - 12:
        return None
    return progress.position(*struct.unpack_from('<3f', buf, off))


def save_info(path):
    """Version id and play time (seconds) of a progress.sav, without full parsing."""
    buf = Path(path).read_bytes()
    table, _ = read_table(buf)
    return {
        'version_id': struct.unpack_from('<I', buf, 4)[0],
        'playtime': table.get(PLAYTIME_HASH, 0),
    }


def parse(path, map_data):
    """Return {category: [bool done per object, in map_data order]} plus metadata."""
    buf = Path(path).read_bytes()
    table, guid_offset = read_table(buf)
    flags = Flags(table, read_guids(buf, guid_offset))
    return {
        'version_id': struct.unpack_from('<I', buf, 4)[0],
        'playtime': table.get(PLAYTIME_HASH, 0),
        'player': player_position(buf, table),
        'done': flags.done(map_data),
        'found': flags.found(map_data),
    }
