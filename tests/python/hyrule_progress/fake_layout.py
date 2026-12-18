"""A made-up PC port's install layout, for tests of what reaches it: one save in any folder, and one install found."""

from pathlib import Path
from typing import Any

from hyrule_progress.core.installs import InstallLayout


class OneSave(InstallLayout):
    """A made-up port's installs: one save in any folder, and one install found."""

    exes = ('port.exe', 'port')

    def has_game_files(self, root: Path) -> bool:
        return True

    def is_install(self, folder: Path) -> bool:
        return True

    def save_root(self, root: Path) -> Path:
        return root

    def saves(self, save_dir: Path) -> list[tuple[int, Path]]:
        return [(0, save_dir / 'slot0')]

    def user_folders(self, folder: Path) -> list[Path]:
        return []

    def known_roots(self) -> list[Path]:
        return []

    def detect_installs(self) -> list[dict[str, Any]]:
        return [{'path': 'found'}]
