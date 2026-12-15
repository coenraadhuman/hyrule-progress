"""TotK Recomp's install folders and saves.

A TotK Recomp folder has the game binary (totk.exe, or totk on Linux), the game files as romfs/romfs.bin with
romfs/index.json, and the saves as profile/save/<user>/slot_0X/progress.sav. Its setup writes where it installed to
in setup.json (%LOCALAPPDATA%\\TotK Recomp, or $XDG_STATE_HOME/totk-recomp)."""

import json
import os
import sys
from pathlib import Path
from typing import Any

from ...core.installs import find_installs, inspect_folder
from ...core.paths import WINDOWS

# Both count on either system: a Windows install on a mounted drive is as good a source of game files and saves.
GAME_EXES = ('totk.exe', 'totk')
GAME_EXE = GAME_EXES[0] if WINDOWS else GAME_EXES[1]
SAVE_FILE = 'progress.sav'
SLOTS = f'slot_0*/{SAVE_FILE}'


def has_game_exe(folder: Path) -> bool:
    return any((folder / name).is_file() for name in GAME_EXES)


def has_game_files(folder: Path) -> bool:
    return (folder / 'romfs' / 'index.json').is_file()


def is_install(folder: Path) -> bool:
    return has_game_files(folder) or (folder / 'profile' / 'save').is_dir() or has_game_exe(folder)


def saves(save_dir: Path) -> list[tuple[int, Path]]:
    try:
        return sorted((int(f.parent.name[-1]), f) for f in Path(save_dir).glob(SLOTS))
    except OSError:
        return []


def save_root(root: Path) -> Path:
    return root / 'profile' / 'save'


def saves_under(folder: Path) -> Path | None:
    """The most recently used <user> folder with slot_0X/progress.sav under `folder` (or folder itself)."""
    folder = Path(folder)
    try:
        if any(folder.glob(SLOTS)):
            return folder
        users = [d for d in folder.glob('*') if d.is_dir() and any(d.glob(SLOTS))]
    except OSError:
        return None
    return max(users, key=lambda d: d.stat().st_mtime) if users else None


def inspect(path: str | Path) -> dict[str, Any]:
    """Check a folder the user picked. Accepts the install folder or anything inside it (romfs, profile, save)."""
    return inspect_folder(path, sys.modules[__name__])


def notes(root: bool, game: bool, has_saves: bool) -> list[str]:
    if not root and not has_saves:
        save = os.path.join('profile', 'save')
        return [f"This doesn't look like a TotK Recomp folder: no {GAME_EXE}, romfs or {save} inside."]
    if not game:
        return [
            'No game files (romfs) here. The map, the collectibles and the quests are built from '
            f"TotK Recomp's game files, so pick the TotK Recomp folder (the one with {GAME_EXE})."
        ]
    if not has_saves:
        return ['No saves yet. Play until the game saves once, and the map will pick it up.']
    return []


def _setup_folder() -> Path:
    if WINDOWS:
        return Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local') / 'TotK Recomp'
    return Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local' / 'state') / 'totk-recomp'


def recomp_last_install() -> Path | None:
    """The folder TotK Recomp's setup installed to last, from the setup's own per-user file, or None."""
    try:
        dest = json.loads((_setup_folder() / 'setup.json').read_text(encoding='utf-8')).get('dest')
    except OSError, ValueError, AttributeError:
        return None
    return Path(dest) if isinstance(dest, str) and os.path.isabs(dest) else None


def detect_installs() -> list[dict[str, Any]]:
    """Look for TotK Recomp installs in the usual places."""
    roots = [Path(os.environ['TOTK_DIR'])] if os.environ.get('TOTK_DIR') else []
    last = recomp_last_install()
    return find_installs(
        [*roots, *([last] if last else [])],
        lambda d: has_game_exe(d) or has_game_files(d),
        inspect,
    )
