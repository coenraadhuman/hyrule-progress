"""How the page's files go out: with a stamp (ETag) the browser asks again with, answered "not modified" while the
file is unchanged, and gzipped for a browser that takes it. Without a stamp the browser kept no copy, and fetched the
page's 0.8 MB script and the 0.5 MB map data whole at every open."""

import gzip
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .filecache import FileCache

PACKED = {'.html', '.js', '.css', '.json', '.svg'}  # text: about a third the size gzipped; pictures are packed already
LEVEL = 6  # gzip's own default: level 9 makes the script 1 % smaller and takes twice as long
NOT_MODIFIED = 304


@dataclass(frozen=True)
class Answer:
    status: int
    body: bytes
    headers: dict[str, str]


def takes_gzip(accept_encoding: str) -> bool:
    """Whether the browser's Accept-Encoding takes gzip (not when it says gzip;q=0)."""
    kinds = (part.replace(' ', '').split(';') for part in accept_encoding.split(','))
    return any(kind[0] == 'gzip' and 'q=0' not in kind[1:] for kind in kinds)


def stamp(path: Path, version: str, packed: bool) -> str:
    """The file's version, modification time and size: a new version of the app, or a rebuild, makes a new one."""
    st = path.stat()
    return f'W/"{version}-{st.st_mtime_ns:x}-{st.st_size:x}{"-gz" if packed else ""}"'


class Served:
    """The answers for the page's files; the gzipped copy of each is kept until the file changes."""

    def __init__(self, version: str) -> None:
        self.version = version
        self._packed = FileCache(lambda path: gzip.compress(path.read_bytes(), LEVEL))

    def answer(self, path: Path, asked: Mapping[str, str], cache: str) -> Answer:
        packed = path.suffix.lower() in PACKED and takes_gzip(asked.get('accept-encoding', ''))
        tag = stamp(path, self.version, packed)
        headers = {'Cache-Control': cache, 'ETag': tag, 'Vary': 'Accept-Encoding'}
        if tag in (t.strip() for t in asked.get('if-none-match', '').split(',')):
            return Answer(NOT_MODIFIED, b'', headers)
        if packed:
            return Answer(200, self._packed.get(path), headers | {'Content-Encoding': 'gzip'})
        return Answer(200, path.read_bytes(), headers)
