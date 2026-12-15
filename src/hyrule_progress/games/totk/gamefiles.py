"""Minimal readers for TotK game files: TotK Recomp romfs.bin, .zs (zstd + dictionaries), SARC, MSBT, BYML."""

import json
from pathlib import Path

import zstandard

from ...core.gamefiles import byml, msbt, sarc

__all__ = ['Romfs', 'byml', 'msbt', 'sarc']


class Romfs:
    """TotK Recomp keeps the romfs as one romfs.bin plus index.json (path, offset, size)."""

    def __init__(self, folder):
        self.folder = Path(folder)
        index = json.loads((self.folder / 'index.json').read_text(encoding='utf-8'))
        self.files = {f['path']: (f['offset'], f['size']) for f in index['files']}
        self._dicts = None

    def raw(self, path):
        off, size = self.files[path]
        with open(self.folder / 'romfs.bin', 'rb') as f:
            f.seek(off)
            return f.read(size)

    def find(self, prefix, suffix=''):
        return sorted(p for p in self.files if p.startswith(prefix) and p.endswith(suffix))

    def dicts(self):
        if self._dicts is None:
            pack = sarc(
                zstandard.ZstdDecompressor().decompress(self.raw('Pack/ZsDic.pack.zs'), max_output_size=1 << 26)
            )
            self._dicts = {n: zstandard.ZstdCompressionDict(d) for n, d in pack.items()}
        return self._dicts

    def read(self, path):
        data = self.raw(path)
        if not path.endswith('.zs'):
            return data
        if path.endswith('.pack.zs'):
            d = self.dicts().get('pack.zsdic')
        elif path.endswith('.bcett.byml.zs'):
            d = self.dicts().get('bcett.byml.zsdic')
        else:
            d = self.dicts().get('zs.zsdic')
        for dic in (d, None):
            try:
                dz = zstandard.ZstdDecompressor(dict_data=dic) if dic else zstandard.ZstdDecompressor()
                return dz.decompress(data, max_output_size=1 << 28)
            except zstandard.ZstdError:
                continue
        raise ValueError(f'cannot decompress {path}')
