"""Where PC ports get installed: the folders every game's install search looks through."""

import os
import string
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from .paths import WINDOWS


def subfolders(folder: Path) -> list[Path]:
    try:
        return [d for d in folder.iterdir() if d.is_dir()]
    except OSError:
        return []


def drives() -> list[Path]:
    """Where games get installed besides the home folder: the drive roots on Windows; on Linux /opt and the
    mounted drives (a Steam Deck's SD card is under /run/media)."""
    if WINDOWS:
        return [Path(f'{d}:/') for d in string.ascii_uppercase if os.path.exists(f'{d}:/')]
    mounts = subfolders(Path('/mnt'))
    for parent in (Path('/media'), Path('/run/media')):  # <drive> or <user>/<drive>
        for d in subfolders(parent):
            mounts += [d, *subfolders(d)]
    return [Path('/opt'), *mounts]


def search_bases() -> list[Path]:
    """The folders whose subfolders may be an install. Fast: a couple of folder levels per drive."""
    found = drives()
    home = Path.home()
    bases = [*found, *[d / 'Games' for d in found], home, home / 'Games', home / 'Desktop', home / 'Downloads']
    if not WINDOWS:
        bases.append(Path(os.environ.get('XDG_DATA_HOME') or home / '.local' / 'share'))
    return bases


def unique(paths: Iterable[Path]) -> list[Path]:
    """The paths without repeats (the same folder reached two ways counts once)."""
    seen, out = set(), []
    for p in paths:
        key = str(p.resolve())
        key = key.lower() if WINDOWS else key
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def find_installs(
    roots: list[Path], looks_like: Callable[[Path], bool], inspect: Callable[[Path], dict[str, Any]]
) -> list[dict[str, Any]]:
    """inspect() of `roots` and of every subfolder of the search bases that looks like an install, keeping the
    ones with game files: those with saves first."""
    for base in search_bases():
        roots = roots + [d for d in subfolders(base) if looks_like(d)]
    infos = [inspect(r) for r in unique(roots)]
    return sorted((i for i in infos if i['ok']), key=lambda i: (not i['save_dir'], not i['game']))
