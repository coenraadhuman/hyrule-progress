"""Minimal readers for Breath of the Wild (Switch) game files: Yaz0, SARC, MSBT, BYML.

Savage Wind keeps the game's romfs extracted as plain files in <data folder>/extracted/romfs, with the DLC
in extracted/aoc1 (and aoc2). Files with a `.s` extension (.sbyml, .smubin, .ssarc, .sbmaptex, ...) are Yaz0
compressed. `.pack` files are SARC archives whose contents may be Yaz0 compressed again.
"""

import struct
import zlib
from pathlib import Path

from ...core.gamefiles import byml, msbt, sarc, yaz0
from ...core.gametext import Messages
from ...core.reads import Reads

FALLBACK_LANG = 'USen'

__all__ = ['Romfs', 'aamp', 'byml', 'msbt', 'sarc', 'yaz0']


class Romfs(Reads):
    """The game files: the base romfs, with the DLC (aoc) folders on top for paths they also have."""

    def __init__(self, extracted):
        self.root = Path(extracted)
        self.base = self.root / 'romfs'
        self.aoc = [p for p in (self.root / 'aoc1', self.root / 'aoc2') if p.is_dir()]
        self._packs = {}

    def without_dlc(self):
        """The same game files as the base game has them, to tell what the DLC adds (the base packs read once)."""
        plain = Romfs(self.root)
        plain.aoc = []
        plain._packs = self._packs
        return plain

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

    def glob(self, pattern):
        """Relative paths matching a glob in the base romfs."""
        return sorted(str(p.relative_to(self.base)).replace('\\', '/') for p in self.base.glob(pattern))

    def pack(self, rel, dlc=True):
        """{name: bytes} of a .pack (cached)."""
        key = (rel, dlc and bool(self.aoc))
        if key not in self._packs:
            self._packs[key] = sarc(self.read(rel, dlc))
        return self._packs[key]

    def messages(self, lang):
        """The game text in `lang` (USen when the game files don't have it), and the language it is in."""
        return self.memo(('messages', lang), lambda: self._messages(lang))

    def _messages(self, lang):
        for code in (lang, FALLBACK_LANG):
            pack = f'Pack/Bootup_{code}.pack'
            if self.exists(pack):
                files = self.pack(pack, dlc=False)
                ssarc = next(n for n in files if n.endswith('.ssarc'))
                return Messages(pack, sarc(files[ssarc])), code
        raise FileNotFoundError('no Pack/Bootup_<language>.pack in the game files')

    def flags(self):
        """{flag name: data type} of every save flag the game knows (GameData/gamedata.ssarc in Bootup.pack)."""
        return self.memo('flags', self._flags)

    def _flags(self):
        lists = sarc(self.pack('Pack/Bootup.pack', dlc=False)['GameData/gamedata.ssarc'])
        return {
            e['DataName']: name.rsplit('/', 1)[-1].rsplit('_', 1)[0]
            for name, data in lists.items()
            for entries in byml(data).values()
            for e in entries
        }


def crc(name):
    """The CRC32 the game names its save flags and parameters by."""
    return zlib.crc32(name.encode('utf-8'))


# AAMP v2: the parameter IO's offset sits at PIO_AT, the root list follows the header (ROOT_AT on). A list is
# (name CRC32, its lists' offset and count, its objects' offset and count), LIST_SIZE bytes; an object (name CRC32,
# its parameters' offset and count) and a parameter (name CRC32, type << 24 | offset) OBJECT_SIZE bytes each.
# Offsets count 4-byte words from where they're read. The parameter types read: bool, f32, int, u32 and strings.
PIO_AT, ROOT_AT, LIST_SIZE, OBJECT_SIZE, WORD = 0x14, 0x30, 12, 8, 4
AAMP_BOOL = 0
AAMP_NUMBERS = {AAMP_BOOL: '<I', 1: '<f', 2: '<i', 17: '<I'}
AAMP_STRINGS = (7, 8, 15, 20)


class _AampReader:
    """Reads the objects of every list, from the root down, into `objects`."""

    def __init__(self, data):
        self.data = data
        self.objects = {}

    def plist(self, at):
        _crc, lists_rel, n_lists, objs_rel, n_objs = struct.unpack_from('<IHHHH', self.data, at)
        for i in range(n_objs):
            self.object(at + objs_rel * WORD + i * OBJECT_SIZE)
        for i in range(n_lists):
            self.plist(at + lists_rel * WORD + i * LIST_SIZE)

    def object(self, at):
        name, params_rel, n_params = struct.unpack_from('<IHH', self.data, at)
        params = self.objects.setdefault(name, {})
        for j in range(n_params):
            self.param(params, at + params_rel * WORD + j * OBJECT_SIZE)

    def param(self, params, at):
        name, word = struct.unpack_from('<II', self.data, at)
        params[name] = self.value(word >> 24, at + (word & 0xFFFFFF) * WORD)

    def value(self, kind, at):
        if kind in AAMP_STRINGS:
            return self.data[at : self.data.index(b'\0', at)].decode('utf-8', 'replace')
        number = AAMP_NUMBERS.get(kind)
        if number is None:
            return None
        v = struct.unpack_from(number, self.data, at)[0]
        return bool(v) if kind == AAMP_BOOL else v


def aamp(data):
    """Objects of an AAMP v2 parameter file (little endian; .bshop shop lists, ...) as
    {object name CRC32: {parameter name CRC32: value}}, from the root list and every list below it.
    Only the parameter types the shop lists use are read (bool, f32, int, u32, strings); others are None."""
    data = yaz0(data)
    assert data[:4] == b'AAMP', 'not AAMP'
    reader = _AampReader(data)
    reader.plist(ROOT_AT + struct.unpack_from('<I', data, PIO_AT)[0])
    return reader.objects
