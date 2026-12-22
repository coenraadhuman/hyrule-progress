"""Yaz0, the compression of most of Breath of the Wild's files (.s*): read by oead's compiled decoder, or by the
app's own where oead isn't built (Linux on ARM)."""

import struct

MAGIC = b'Yaz0'


def compiled():
    """oead's Yaz0 decoder (compiled: about 30 times quicker than _python below), or None where it isn't built (Linux
    on ARM)."""
    try:
        from oead import InvalidDataError, yaz0
    except ImportError:
        return None

    def decompress(data):
        try:
            return bytes(yaz0.decompress(data))
        except InvalidDataError as e:  # as the app's own decoder's damaged files: a ValueError (UNREADABLE)
            raise ValueError(f'damaged Yaz0: {e}') from e

    return decompress


COMPILED = compiled()


def decompress(data):
    """Decompress Yaz0 (returns data unchanged when it isn't Yaz0)."""
    if data[:4] != MAGIC:
        return data
    return COMPILED(data) if COMPILED else _python(data)


def _python(data):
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
