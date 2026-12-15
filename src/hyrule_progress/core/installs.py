"""Where PC ports get installed: the folders every game's install search looks through."""

import os
import string
from collections.abc import Callable, Iterable
from pathlib import Path
from types import ModuleType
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


PARENTS_SEARCHED = 4  # a folder picked inside an install may be this deep in it (romfs/Pack, save/save_0/0)


def inspect_folder(path: str | Path, layout: ModuleType) -> dict[str, Any]:
    """Check a folder the user picked: the install, or anything inside it, or a plain save folder.

    `layout` is the game's install module: is_install(folder), has_game_files(root), save_root(root),
    saves_under(folder), saves(save_dir), has_game_exe(root) and notes(root, game, has_saves).
    """
    p = Path(path).expanduser()
    info: dict[str, Any] = {'input': str(p), 'path': str(p), 'game': False, 'save_dir': None, 'slots': 0, 'notes': []}
    if not p.is_dir():
        return {**info, 'ok': False, 'notes': ['This folder does not exist.']}
    root = next((c for c in [p, *list(p.parents)[:PARENTS_SEARCHED]] if layout.is_install(c)), None)
    if root:
        info['path'] = str(root)
        info['game'] = layout.has_game_files(root)
        save_dir = layout.saves_under(layout.save_root(root))
    else:
        save_dir = layout.saves_under(p) or layout.saves_under(p / 'save')  # a plain save folder (an emulator's)
    if save_dir:
        info['save_dir'] = str(save_dir)
        info['slots'] = len(layout.saves(save_dir))
    info['notes'] = layout.notes(bool(root), info['game'], bool(save_dir))
    info['ok'] = bool(info['game'])
    info['exe'] = bool(root and layout.has_game_exe(root))
    return info
