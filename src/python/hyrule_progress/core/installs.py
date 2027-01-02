"""Where PC ports get installed and how their installs are checked: the folders every game's install search looks
through, and what all ports share once their own layout (InstallLayout) says where things are."""

import os
import string
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, ClassVar

from .game import PortStart
from .livereply import Dialect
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


def inspect_folder(path: str | Path, layout: InstallLayout) -> dict[str, Any]:
    """Check a folder the user picked: the install, or anything inside it, or a plain save folder."""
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


NO_SAVES = 'No saves yet. Play until the game saves once, and the map will pick it up.'


class InstallLayout(ABC):
    """Where a PC port keeps its game binary, game files and saves, and how it is started and followed. Each game's
    install module says that; this finds and checks its installs."""

    name: ClassVar[str]  # the port, as the notes name it
    exes: ClassVar[tuple[str, str]]  # its binary on Windows and on Linux: either counts on any system (a mounted drive)
    inside: ClassVar[str]  # what an install has inside, for the note on a folder that isn't one
    files: ClassVar[str]  # where its game files are, for the note on an install without them
    where: ClassVar[str]  # which folder to pick instead ({exe}: the binary)
    start: ClassVar[PortStart | None] = None  # how ▶ Play starts it with its control socket on
    speaks: ClassVar[Dialect | None] = None  # how that socket talks, for a port that has one

    @property
    def game_exe(self) -> str:
        return self.exes[0] if WINDOWS else self.exes[1]

    def has_game_exe(self, folder: Path) -> bool:
        return any((folder / name).is_file() for name in self.exes)

    @abstractmethod
    def has_game_files(self, root: Path) -> bool: ...

    @abstractmethod
    def is_install(self, folder: Path) -> bool: ...

    @abstractmethod
    def save_root(self, root: Path) -> Path:
        """Where an install keeps its users' save folders."""

    @abstractmethod
    def saves(self, save_dir: Path) -> list[tuple[int, Path]]:
        """(slot, save file) in a save folder, by slot; [] when it has none or can't be read."""

    @abstractmethod
    def user_folders(self, folder: Path) -> list[Path]:
        """The subfolders of `folder` that may be a user's save folder."""

    @abstractmethod
    def known_roots(self) -> list[Path]:
        """Installs looked at before the search: the folder the player set, and the port's own record of it."""

    def saves_under(self, folder: Path) -> Path | None:
        """`folder` when it holds saves, else its most recently used user folder that does, or None."""
        folder = Path(folder)
        if self.saves(folder):
            return folder
        try:
            users = [d for d in self.user_folders(folder) if self.saves(d)]
        except OSError:
            return None
        return max(users, key=lambda d: d.stat().st_mtime, default=None)

    def notes(self, root: bool, game: bool, has_saves: bool) -> list[str]:
        if not root and not has_saves:
            return [f"This doesn't look like a {self.name} folder: no {self.game_exe}, {self.inside} inside."]
        if not game:
            pick = self.where.format(exe=self.game_exe)
            return [
                f'No game files ({self.files}) here. The map, the collectibles and the quests are built from '
                f"{self.name}'s game files, so pick the {self.name} folder ({pick})."
            ]
        return [] if has_saves else [NO_SAVES]

    def inspect(self, path: str | Path) -> dict[str, Any]:
        """Check a folder the user picked: the install, or anything inside it, or a plain save folder."""
        return inspect_folder(path, self)

    def detect_installs(self) -> list[dict[str, Any]]:
        """The port's installs in the usual places, those with saves first."""
        return find_installs(self.known_roots(), lambda d: self.has_game_exe(d) or self.has_game_files(d), self.inspect)
