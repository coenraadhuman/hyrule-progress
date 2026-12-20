"""Minimal readers for the file formats both games use: Yaz0, SARC archives, MSBT message files, BYML documents."""

import struct
from typing import Literal

UNREADABLE = (KeyError, IndexError, ValueError, struct.error, OSError)  # a damaged game file: what it holds is left out


def yaz0(data):
    """Decompress Yaz0 (returns data unchanged when it isn't Yaz0)."""
    if data[:4] != b'Yaz0':
        return data
    size = struct.unpack_from('>I', data, 4)[0]
    out = bytearray(size)
    src, dst, n = 16, 0, len(data)
    while dst < size and src < n:
        code = data[src]
        src += 1
        if code == 0xFF and src + 8 <= n and dst + 8 <= size:  # 8 literal bytes
            out[dst : dst + 8] = data[src : src + 8]
            src += 8
            dst += 8
            continue
        for bit in range(8):
            if dst >= size:
                break
            if code & (0x80 >> bit):
                out[dst] = data[src]
                dst += 1
                src += 1
                continue
            b1, b2 = data[src], data[src + 1]
            src += 2
            back = ((b1 & 0x0F) << 8 | b2) + 1
            length = b1 >> 4
            if length == 0:
                length = data[src] + 0x12
                src += 1
            else:
                length += 2
            start = dst - back
            if back >= length:
                out[dst : dst + length] = out[start : start + length]
            else:  # overlapping copy: repeat the pattern
                chunk = out[start:dst]
                out[dst : dst + length] = (chunk * (length // back + 1))[:length]
            dst += length
    return bytes(out)


def sarc(data):
    """{name: bytes} of a SARC archive."""
    data = yaz0(data)
    if data[:4] != b'SARC':
        raise ValueError('not a SARC')
    e = '<' if data[6:8] == b'\xff\xfe' else '>'
    data_start = struct.unpack_from(e + 'I', data, 0x0C)[0]
    sfat = 0x14
    count = struct.unpack_from(e + 'H', data, sfat + 6)[0]
    nodes = [struct.unpack_from(e + 'IIII', data, sfat + 12 + i * 16) for i in range(count)]
    names_start = sfat + 12 + count * 16 + 8
    out = {}
    for _hash, attr, start, end in nodes:
        if attr & 0x01000000:
            name_off = (attr & 0xFFFF) * 4
            name = data[names_start + name_off : data.index(b'\0', names_start + name_off)].decode('utf-8')
        else:
            name = f'{_hash:08x}'
        out[name] = data[data_start + start : data_start + end]
    return out


def _clean_msbt_text(raw):
    """UTF-16LE text with control tags (0x0E group type size data, 0x0F close) removed."""
    out = []
    i = 0
    n = len(raw) // 2
    chars = struct.unpack(f'<{n}H', raw[: n * 2])
    while i < n:
        c = chars[i]
        if c == 0:
            break
        if c == 0x0E:
            size = chars[i + 3] if i + 3 < n else 0
            i += 4 + size // 2
            continue
        if c == 0x0F:
            i += 3
            continue
        out.append(chr(c))
        i += 1
    return ''.join(out)


def msbt(data):
    """{label: text} of an MSBT message file (little endian, as on Switch)."""
    data = yaz0(data)
    if data[:8] != b'MsgStdBn':
        raise ValueError('not MSBT')
    e = '<' if data[8:10] == b'\xff\xfe' else '>'
    sections = struct.unpack_from(e + 'H', data, 0x0E)[0]
    off = 0x20
    labels, texts = {}, []
    for _ in range(sections):
        magic = data[off : off + 4]
        size = struct.unpack_from(e + 'I', data, off + 4)[0]
        body = off + 16
        if magic == b'LBL1':
            groups = struct.unpack_from(e + 'I', data, body)[0]
            for g in range(groups):
                cnt, loff = struct.unpack_from(e + 'II', data, body + 4 + g * 8)
                p = body + loff
                for _ in range(cnt):
                    ln = data[p]
                    name = data[p + 1 : p + 1 + ln].decode('utf-8')
                    idx = struct.unpack_from(e + 'I', data, p + 1 + ln)[0]
                    labels[name] = idx
                    p += 1 + ln + 4
        elif magic == b'TXT2':
            cnt = struct.unpack_from(e + 'I', data, body)[0]
            offs = [struct.unpack_from(e + 'I', data, body + 4 + i * 4)[0] for i in range(cnt)] + [size]
            texts = [_clean_msbt_text(data[body + offs[i] : body + offs[i + 1]]) for i in range(cnt)]
        off = body + size
        off = (off + 15) & ~15
    return {name: texts[idx] for name, idx in labels.items() if idx < len(texts)}


ARRAY, DICT = 0xC0, 0xC1
_WIDE = {0xD4: 'q', 0xD5: 'Q', 0xD6: 'd'}  # 64-bit values: stored at the offset the node holds


class _Byml:
    """A BYML document being read: its byte order and its key and string tables."""

    def __init__(self, data):
        self.data = data
        self.e = '<' if data[:2] == b'YB' else '>'
        self.order: Literal['little', 'big'] = 'little' if self.e == '<' else 'big'
        self.u32 = struct.Struct(self.e + 'I')
        _ver, key_off, str_off, self.root = struct.unpack_from(self.e + 'HIII', data, 2)
        self.keys, self.strings = self._table(key_off), self._table(str_off)

    def _count(self, off):
        return int.from_bytes(self.data[off + 1 : off + 4], self.order)

    def _table(self, off):
        if not off:
            return []
        offs = struct.unpack_from(f'{self.e}{self._count(off)}I', self.data, off + 4)
        return [self.data[off + o : self.data.index(b'\0', off + o)].decode('utf-8') for o in offs]

    def reinterpret(self, raw, fmt):
        """The node's 32 bits read as another type ('i' signed, 'f' float)."""
        return struct.unpack(self.e + fmt, self.u32.pack(raw))[0]

    def value(self, kind, raw):
        if kind in (ARRAY, DICT):
            return self.node(raw)
        if kind in _WIDE:
            return struct.unpack_from(self.e + _WIDE[kind], self.data, raw)[0]
        read = _INLINE.get(kind)
        return read(self, raw) if read else raw  # 0xD3 (u32) and unknown kinds: the number itself

    def node(self, off):
        kind = self.data[off]
        if kind == ARRAY:
            return self._array(off)
        if kind == DICT:
            return self._dict(off)
        raise ValueError(f'unsupported BYML node 0x{kind:02x}')

    def _array(self, off):
        cnt = self._count(off)
        kinds = self.data[off + 4 : off + 4 + cnt]
        values = off + 4 + ((cnt + 3) & ~3)
        return [self.value(kinds[i], self.u32.unpack_from(self.data, values + i * 4)[0]) for i in range(cnt)]

    def _dict(self, off):
        out = {}
        for i in range(self._count(off)):
            p = off + 4 + i * 8
            key = self.keys[int.from_bytes(self.data[p : p + 3], self.order)]
            out[key] = self.value(self.data[p + 3], self.u32.unpack_from(self.data, p + 4)[0])
        return out


# values stored in the node itself, by kind
_INLINE = {
    0xA0: lambda doc, raw: doc.strings[raw],
    0xD0: lambda _doc, raw: bool(raw),
    0xD1: lambda doc, raw: doc.reinterpret(raw, 'i'),
    0xD2: lambda doc, raw: doc.reinterpret(raw, 'f'),
    0xFF: lambda _doc, _raw: None,
}


def byml(data):
    """Parse a BYML (v2-v4) document into Python objects."""
    doc = _Byml(yaz0(data))
    return doc.node(doc.root) if doc.root else None
