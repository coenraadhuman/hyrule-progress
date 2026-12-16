"""Minimal readers for TotK game files: TotK Recomp romfs.bin, .zs (zstd + dictionaries), SARC, MSBT, BYML."""

import json
from pathlib import Path

import zstandard

from ...core.gamefiles import byml, msbt, sarc

__all__ = ['Messages', 'Romfs', 'basename', 'byml', 'msbt', 'sarc']


def basename(path):
    """The actor (or other) name in a game path: 'Work/Actor/Npc_oasis012.engine__actor__ActorParam.gyml' ->
    'Npc_oasis012'; '' for none."""
    return path.rsplit('/', 1)[-1].split('.', 1)[0] if path else ''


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

    def newest(self, prefix, suffix=''):
        """The newest version of a file the game keeps one per update (RSDB/Challenge.Product.<n>...)."""
        return self.find(prefix, suffix)[-1]

    def messages(self, lang):
        """The game's text in one language."""
        path = self.newest(f'Mals/{lang}.Product.', '.sarc.zs')
        return Messages(path, sarc(self.read(path)))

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


class Messages:
    """The game's text in one language (Mals/<lang>): an archive of MSBT files, {label: text} each."""

    def __init__(self, path, files):
        self.path, self.files = path, files

    def file(self, name):
        """{label: text} of 'ActorMsg/Npc' and the like; {} when the language doesn't have that file."""
        data = self.files.get(f'{name}.msbt')
        return msbt(data) if data is not None else {}

    def merged(self, *names):
        """Several files as one; a later file's label wins."""
        return {label: text for name in names for label, text in self.file(name).items()}
