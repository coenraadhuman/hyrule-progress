"""Minimal readers for Breath of the Wild (Switch) game files: Yaz0, SARC, MSBT, BYML.

Savage Wind keeps the game's romfs extracted as plain files in <data folder>/extracted/romfs, with the DLC
in extracted/aoc1 (and aoc2). Files with a `.s` extension (.sbyml, .smubin, .ssarc, .sbmaptex, ...) are Yaz0
compressed. `.pack` files are SARC archives whose contents may be Yaz0 compressed again.
"""

import struct
from pathlib import Path

from ...core.gamefiles import byml, msbt, sarc, yaz0

__all__ = ['Romfs', 'aamp', 'byml', 'msbt', 'sarc', 'yaz0']


class Romfs:
    """The game files: the base romfs, with the DLC (aoc) folders on top for paths they also have."""

    def __init__(self, extracted):
        self.root = Path(extracted)
        self.base = self.root / 'romfs'
        self.aoc = [p for p in (self.root / 'aoc1', self.root / 'aoc2') if p.is_dir()]
        self._packs = {}

    def path(self, rel, dlc=True):
        if dlc:
            for a in self.aoc:
                p = a / rel
                if p.is_file():
                    return p
        p = self.base / rel
        return p if p.is_file() else None

    def exists(self, rel):
        return self.path(rel) is not None

    def read(self, rel, dlc=True):
        p = self.path(rel, dlc)
        if p is None:
            raise FileNotFoundError(rel)
        return yaz0(p.read_bytes())

    def glob(self, pattern, dlc=False):
        """Relative paths matching a glob in the base romfs (and with `dlc`, in the DLC folders too), once each."""
        roots = [self.base, *self.aoc] if dlc else [self.base]
        return sorted({str(p.relative_to(r)).replace('\\', '/') for r in roots for p in r.glob(pattern)})

    def pack(self, rel, dlc=True):
        """{name: bytes} of a .pack (cached)."""
        key = (rel, dlc)
        if key not in self._packs:
            self._packs[key] = sarc(self.read(rel, dlc))
        return self._packs[key]


def aamp(data):
    """Objects of an AAMP v2 parameter file (little endian; .bshop shop lists, ...) as
    {object name CRC32: {parameter name CRC32: value}}, from the root list and every list below it.
    Only the parameter types the shop lists use are read (bool, f32, int, u32, strings); others are None."""
    data = yaz0(data)
    assert data[:4] == b'AAMP', 'not AAMP'
    pio_off = struct.unpack_from('<I', data, 0x14)[0]
    out = {}

    def value(t, off):
        if t == 0:
            return bool(struct.unpack_from('<I', data, off)[0])
        if t == 1:
            return struct.unpack_from('<f', data, off)[0]
        if t == 2:
            return struct.unpack_from('<i', data, off)[0]
        if t == 17:
            return struct.unpack_from('<I', data, off)[0]
        if t in (7, 8, 15, 20):
            return data[off : data.index(b'\0', off)].decode('utf-8', 'replace')
        return None

    def plist(off):
        _crc, lists_rel, n_lists, objs_rel, n_objs = struct.unpack_from('<IHHHH', data, off)
        for i in range(n_objs):
            o = off + objs_rel * 4 + i * 8
            ocrc, params_rel, n_params = struct.unpack_from('<IHH', data, o)
            params = out.setdefault(ocrc, {})
            for j in range(n_params):
                p = o + params_rel * 4 + j * 8
                pcrc, word = struct.unpack_from('<II', data, p)
                params[pcrc] = value(word >> 24, p + (word & 0xFFFFFF) * 4)
        for i in range(n_lists):
            plist(off + lists_rel * 4 + i * 12)

    plist(0x30 + pio_off)
    return out
