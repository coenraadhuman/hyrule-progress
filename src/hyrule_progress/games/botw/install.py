"""Savage Wind's install folders and saves.

Savage Wind keeps its game files, saves and settings in one data folder: next to savagewind.exe on Windows,
~/.local/share/savagewind on Linux, or SAVAGEWIND_DATA_ROOT. It has extracted/romfs (the game files),
save/save_0/<slot>/game_data.sav and savagewind.ini."""

import os
from pathlib import Path
from typing import Any

from ...core.installs import find_installs
from ...core.paths import MACOS, WINDOWS

GAME_EXES = ('savagewind.exe', 'savagewind')
GAME_EXE = GAME_EXES[0] if WINDOWS else GAME_EXES[1]
SAVE_FILE = 'game_data.sav'


def has_game_exe(folder: Path) -> bool:
    return any((folder / name).is_file() for name in GAME_EXES)


def is_data_folder(folder: Path) -> bool:
    return (
        (folder / 'extracted' / 'romfs').is_dir()
        or (folder / 'save').is_dir()
        or (folder / 'savagewind.ini').is_file()
        or has_game_exe(folder)
    )


def slot_dirs(folder: Path) -> list[Path]:
    try:
        return [d for d in Path(folder).iterdir() if d.is_dir() and d.name.isdigit() and (d / SAVE_FILE).is_file()]
    except OSError:
        return []


def saves(save_dir: Path) -> list[tuple[int, Path]]:
    return sorted((int(d.name), d / SAVE_FILE) for d in slot_dirs(save_dir))


def saves_under(folder: Path) -> Path | None:
    """The most recently used save_N folder (with <slot>/game_data.sav) under `folder` (or folder itself)."""
    folder = Path(folder)
    if slot_dirs(folder):
        return folder
    try:
        users = [d for d in folder.glob('save_*') if d.is_dir() and slot_dirs(d)]
    except OSError:
        return None
    return max(users, key=lambda d: d.stat().st_mtime) if users else None


def _data_folder_of(p: Path) -> Path | None:
    return next((cand for cand in [p, *list(p.parents)[:4]] if is_data_folder(cand)), None)


def inspect(path: str | Path) -> dict[str, Any]:
    """Check a folder the user picked. Accepts the data folder or anything inside it (extracted, save, ...)."""
    p = Path(path).expanduser()
    info: dict[str, Any] = {'input': str(p), 'path': str(p), 'game': False, 'save_dir': None, 'slots': 0, 'notes': []}
    if not p.is_dir():
        return {**info, 'ok': False, 'notes': ['This folder does not exist.']}
    root = _data_folder_of(p)
    if root:
        info['path'] = str(root)
        info['game'] = (root / 'extracted' / 'romfs' / 'Pack' / 'Bootup.pack').is_file()
        save_dir = saves_under(root / 'save')
    else:
        save_dir = saves_under(p) or saves_under(p / 'save')  # a plain save folder (e.g. from an emulator)
    if save_dir:
        info['save_dir'] = str(save_dir)
        info['slots'] = len(slot_dirs(save_dir))
    info['notes'] = _notes(bool(root), info['game'], bool(save_dir))
    info['ok'] = bool(info['game'])
    info['exe'] = bool(root and has_game_exe(root))
    return info


def _notes(root: bool, game: bool, saves: bool) -> list[str]:
    if not root and not saves:
        return [f"This doesn't look like a Savage Wind folder: no {GAME_EXE}, extracted or save folder inside."]
    if not game:
        return [
            'No game files (extracted/romfs) here. The map, the collectibles and the quests are '
            "built from Savage Wind's game files, so pick the Savage Wind folder (the one with "
            f'{GAME_EXE}, or its data folder with extracted and save).'
        ]
    if not saves:
        return ['No saves yet. Play until the game saves once, and the map will pick it up.']
    return []


def recomp_last_install() -> Path | None:
    """Savage Wind's data folder from SAVAGEWIND_DATA_ROOT, or its default: ~/.local/share/savagewind on Linux,
    ~/Library/Application Support/local.savagewind on macOS."""
    if os.environ.get('SAVAGEWIND_DATA_ROOT'):
        return Path(os.environ['SAVAGEWIND_DATA_ROOT'])
    if MACOS:
        return Path.home() / 'Library' / 'Application Support' / 'local.savagewind'
    if not WINDOWS:
        return Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share') / 'savagewind'
    return None


def detect_installs() -> list[dict[str, Any]]:
    """Look for Savage Wind folders in the usual places."""
    roots = [Path(os.environ['BOTW_DIR'])] if os.environ.get('BOTW_DIR') else []
    last = recomp_last_install()
    return find_installs(
        [*roots, *([last] if last else [])],
        lambda d: has_game_exe(d) or (d / 'extracted' / 'romfs').is_dir(),
        inspect,
    )
