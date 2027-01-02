"""TotK Recomp's install folders and saves.

A TotK Recomp folder has the game binary (totk.exe, or totk on Linux), the game files as romfs/romfs.bin with
romfs/index.json, and the saves as profile/save/<user>/slot_0X/progress.sav. Its setup writes where it installed to
in setup.json (%LOCALAPPDATA%\\TotK Recomp, or $XDG_STATE_HOME/totk-recomp)."""

import json
import os
from pathlib import Path

from ...core.game import PortStart
from ...core.installs import InstallLayout
from ...core.livereply import Dialect
from ...core.paths import WINDOWS

SLOTS = 'slot_0*/progress.sav'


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


# its connection for map apps (0.6.0, its docs/control.md): Link's position and the way he faces, read only
TOTK_RECOMP = Dialect('totk:', 'No save loaded', 'control_port', teleports=False)


class TotkRecomp(InstallLayout):
    name = 'TotK Recomp'
    # on in its menu, or with TOTK_CONTROL=<port>; its AppImage only sets it up, and it finds its files beside itself
    start = PortStart(name, None, 'TOTK_CONTROL', None)
    speaks = TOTK_RECOMP
    exes = ('totk.exe', 'totk')
    inside = f'romfs or {os.path.join("profile", "save")}'
    files = 'romfs'
    where = 'the one with {exe}'

    def has_game_files(self, root: Path) -> bool:
        return (root / 'romfs' / 'index.json').is_file()

    def is_install(self, folder: Path) -> bool:
        return self.has_game_files(folder) or self.save_root(folder).is_dir() or self.has_game_exe(folder)

    def save_root(self, root: Path) -> Path:
        return root / 'profile' / 'save'

    def saves(self, save_dir: Path) -> list[tuple[int, Path]]:
        try:
            return sorted((int(f.parent.name[-1]), f) for f in Path(save_dir).glob(SLOTS))
        except OSError:
            return []

    def user_folders(self, folder: Path) -> list[Path]:
        return [d for d in folder.glob('*') if d.is_dir()]

    def known_roots(self) -> list[Path]:
        """TOTK_DIR, then where TotK Recomp's setup installed to."""
        env = [Path(os.environ['TOTK_DIR'])] if os.environ.get('TOTK_DIR') else []
        return [*env, *filter(None, [recomp_last_install()])]


LAYOUT = TotkRecomp()
