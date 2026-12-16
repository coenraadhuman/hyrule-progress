"""Made-up game files, written the way the games lay them out: SARC archives, MSBT message files, BYML documents
and TotK Recomp's romfs.bin with its index.json. Small, and nothing from the games themselves."""

import json
import struct
from pathlib import Path

import zstandard

LE_BOM = b'\xff\xfe'
NAMED = 0x01000000  # a SARC node whose name is in the name table


def _pad(data: bytes, to: int, fill: bytes = b'\0') -> bytes:
    return data.ljust(-(-len(data) // to) * to, fill)


def sarc(files: dict[str, bytes], unnamed: dict[int, bytes] | None = None) -> bytes:
    """A little-endian SARC archive of `files` (and of `unnamed` files, known only by their hash)."""
    names, nodes, data = b'', [], b''
    entries = []
    for name, body in files.items():
        entries.append((0, NAMED | (len(names) // 4), body))
        names += _pad(name.encode() + b'\0', 4)
    entries += [(h, 0, body) for h, body in (unnamed or {}).items()]
    for h, attr, body in entries:
        nodes.append(struct.pack('<IIII', h, attr, len(data), len(data) + len(body)))
        data = _pad(data + body, 8)
    sfat = b'SFAT' + struct.pack('<HHI', 12, len(nodes), 0x65) + b''.join(nodes)
    sfnt = b'SFNT' + struct.pack('<HH', 8, 0) + names
    data_start = 0x14 + len(sfat) + len(sfnt)
    header = b'SARC' + struct.pack('<H', 0x14) + LE_BOM
    header += struct.pack('<IIHH', data_start + len(data), data_start, 0x100, 0)
    return header + sfat + sfnt + data


def text(*parts: str | tuple[int, ...]) -> bytes:
    """MSBT text: strings, and control tags as tuples of UTF-16 units (0x0E group type size params / 0x0F ...)."""
    units: list[int] = []
    for part in parts:
        units += [ord(c) for c in part] if isinstance(part, str) else list(part)
    return struct.pack(f'<{len(units) + 1}H', *units, 0)


def _section(magic: bytes, body: bytes) -> bytes:
    return _pad(magic + struct.pack('<I', len(body)) + bytes(8) + body, 16, b'\xab')


def msbt(texts: dict[str, bytes], extra_labels: dict[str, int] | None = None) -> bytes:
    """An MSBT message file: one label group, empty attributes, `texts` in order (and labels to other numbers)."""
    labels = {**{name: i for i, name in enumerate(texts)}, **(extra_labels or {})}
    lbl = struct.pack('<III', 1, len(labels), 12)
    for name, i in labels.items():
        lbl += bytes([len(name)]) + name.encode() + struct.pack('<I', i)
    first = 4 + 4 * len(texts)
    offsets, body = [], b''
    for t in texts.values():
        offsets.append(first + len(body))
        body += t
    txt = struct.pack(f'<{len(texts) + 1}I', len(texts), *offsets) + body
    head = (b'MsgStdBn' + LE_BOM + bytes(4) + struct.pack('<H', 3)).ljust(0x20, b'\0')
    attributes = _section(b'ATR1', struct.pack('<II', len(texts), 0))  # read past, as the game's are
    return head + _section(b'LBL1', lbl) + attributes + _section(b'TXT2', txt)


class Typed:
    """A BYML value written with a type of its own: 0xD3 (u32), 0xD4 (i64), 0xD6 (f64) or any other."""

    def __init__(self, kind: int, value: int | float):
        self.kind, self.value = kind, value


WIDE = {0xD4: '<q', 0xD5: '<Q', 0xD6: '<d'}


class _Byml:
    def __init__(self, root: object):
        self.keys: set[str] = set()
        self.strings: set[str] = set()
        self._collect(root)
        self.key_list, self.string_list = sorted(self.keys), sorted(self.strings)
        self.out = bytearray(16)

    def _collect(self, o: object) -> None:
        if isinstance(o, dict):
            self.keys |= set(o)
            for v in o.values():
                self._collect(v)
        elif isinstance(o, list):
            for v in o:
                self._collect(v)
        elif isinstance(o, str):
            self.strings.add(o)

    def _append(self, data: bytes) -> int:
        at = len(self.out)
        self.out += _pad(data, 4)
        return at

    def table(self, strings: list[str]) -> int:
        if not strings:
            return 0
        offsets, body = [], b''
        first = 4 + 4 * (len(strings) + 1)
        for s in strings:
            offsets.append(first + len(body))
            body += s.encode() + b'\0'
        offsets.append(first + len(body))
        head = b'\xc2' + len(strings).to_bytes(3, 'little')
        return self._append(head + struct.pack(f'<{len(offsets)}I', *offsets) + body)

    def value(self, o: object) -> tuple[int, int]:
        if isinstance(o, Typed):
            if o.kind in WIDE:
                return o.kind, self._append(struct.pack(WIDE[o.kind], o.value))
            return o.kind, int(o.value)
        if o is None:
            return 0xFF, 0
        if isinstance(o, bool):
            return 0xD0, int(o)
        if isinstance(o, int):
            return 0xD1, struct.unpack('<I', struct.pack('<i', o))[0]
        if isinstance(o, float):
            return 0xD2, struct.unpack('<I', struct.pack('<f', o))[0]
        if isinstance(o, str):
            return 0xA0, self.string_list.index(o)
        return (0xC1 if isinstance(o, dict) else 0xC0), self.node(o)

    def node(self, o: object) -> int:
        if isinstance(o, dict):
            entries = [(self.key_list.index(k), *self.value(v)) for k, v in o.items()]
            body = b''.join(k.to_bytes(3, 'little') + bytes([t]) + struct.pack('<I', raw) for k, t, raw in entries)
            return self._append(b'\xc1' + len(entries).to_bytes(3, 'little') + body)
        assert isinstance(o, list)
        values = [self.value(v) for v in o]
        types = _pad(bytes(t for t, _ in values), 4)
        body = types + b''.join(struct.pack('<I', raw) for _, raw in values)
        return self._append(b'\xc0' + len(values).to_bytes(3, 'little') + body)

    def write(self, root: object) -> bytes:
        keys, strings = self.table(self.key_list), self.table(self.string_list)
        top = self.node(root) if root is not None else 0
        self.out[:16] = b'YB' + struct.pack('<HIII', 7, keys, strings, top)
        return bytes(self.out)


def byml(root: object) -> bytes:
    """A little-endian BYML document of dicts, lists, strings, numbers, bools and None (and Typed values)."""
    return _Byml(root).write(root)


def romfs(folder: Path, files: dict[str, bytes]) -> Path:
    """TotK Recomp's romfs folder: every file back to back in romfs.bin, where each is in index.json."""
    folder.mkdir(parents=True, exist_ok=True)
    index, blob = [], b''
    for path, data in files.items():
        index.append({'path': path, 'offset': len(blob), 'size': len(data)})
        blob += data
    (folder / 'romfs.bin').write_bytes(blob)
    (folder / 'index.json').write_text(json.dumps({'files': index}))
    return folder


def zs(data: bytes, dictionary: bytes | None = None) -> bytes:
    """zstd, as the game's .zs files (with one of the game's dictionaries, or none)."""
    if dictionary is None:
        return zstandard.ZstdCompressor().compress(data)
    d = zstandard.ZstdCompressionDict(dictionary, dict_type=zstandard.DICT_TYPE_RAWCONTENT)
    return zstandard.ZstdCompressor(dict_data=d).compress(data)
