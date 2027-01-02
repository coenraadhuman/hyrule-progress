"""Savage Wind's install folders and saves.

Savage Wind keeps its game files, saves and settings in one data folder: next to savagewind.exe on Windows,
~/.local/share/savagewind on Linux, or SAVAGEWIND_DATA_ROOT. It has extracted/romfs (the game files),
save/save_0/<slot>/game_data.sav and savagewind.ini."""

import os
from pathlib import Path

from ...core.game import PortStart
from ...core.installs import InstallLayout
from ...core.livereply import Dialect
from ...core.paths import MACOS, WINDOWS

SAVE_FILE = 'game_data.sav'


def savagewind_data_folder() -> Path | None:
    """Savage Wind's data folder from SAVAGEWIND_DATA_ROOT, or its default: ~/.local/share/savagewind on Linux,
    ~/Library/Application Support/local.savagewind on macOS."""
    if os.environ.get('SAVAGEWIND_DATA_ROOT'):
        return Path(os.environ['SAVAGEWIND_DATA_ROOT'])
    if MACOS:
        return Path.home() / 'Library' / 'Application Support' / 'local.savagewind'
    if not WINDOWS:
        return Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share') / 'savagewind'
    return None


# Savage Wind's control port: Link's position (with the camera's yaw) and `goto`
SAVAGE_WIND = Dialect('swr:', 'No world loaded', 'savagewind_control_port', teleports=True)


class SavageWind(InstallLayout):
    name = 'Savage Wind'
    # its AppImage (Savage_Wind-<version>.AppImage) opens its control port with SAVAGEWIND_CONTROL=<port>
    start = PortStart(name, 'savage', 'SAVAGEWIND_CONTROL', 'SAVAGEWIND_DATA_ROOT')
    speaks = SAVAGE_WIND
    exes = ('savagewind.exe', 'savagewind')
    inside = 'extracted or save folder'
    files = 'extracted/romfs'
    where = 'the one with {exe}, or its data folder with extracted and save'

    def has_game_files(self, root: Path) -> bool:
        return (root / 'extracted' / 'romfs' / 'Pack' / 'Bootup.pack').is_file()

    def is_install(self, folder: Path) -> bool:
        markers = (folder / 'extracted' / 'romfs', folder / 'save')
        return any(d.is_dir() for d in markers) or (folder / 'savagewind.ini').is_file() or self.has_game_exe(folder)

    def save_root(self, root: Path) -> Path:
        return root / 'save'

    def saves(self, save_dir: Path) -> list[tuple[int, Path]]:
        try:
            slots = [d for d in Path(save_dir).iterdir() if d.is_dir() and d.name.isdigit()]
        except OSError:
            return []
        return sorted((int(d.name), d / SAVE_FILE) for d in slots if (d / SAVE_FILE).is_file())

    def user_folders(self, folder: Path) -> list[Path]:
        return [d for d in folder.glob('save_*') if d.is_dir()]

    def known_roots(self) -> list[Path]:
        """BOTW_DIR, then Savage Wind's own data folder."""
        env = [Path(os.environ['BOTW_DIR'])] if os.environ.get('BOTW_DIR') else []
        return [*env, *filter(None, [savagewind_data_folder()])]


LAYOUT = SavageWind()
