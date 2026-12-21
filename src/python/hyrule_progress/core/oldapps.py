"""The two apps Hyrule Progress is made from, BotW Progress Map and TotK Progress Map, kept their data in folders of
their own beside Hyrule Progress's (BotWProgressMap, TotKProgressMap). On first start, before Hyrule Progress has
settings of its own, it copies each game's settings from them, and from BotW Progress Map its markers and built data
(its map tiles still fit; the map data is brought up to date). Their folders stay as they were, so going back to
either app loses nothing. Later, Settings imports from the old app of the game shown (OldApp) and exports its
markers back to it."""

import shutil
from pathlib import Path

from . import usermarkers
from .config import GAME_KEYS, game_dir, load_config, save_config

OLD_APPS = {'botw': 'BotWProgressMap', 'totk': 'TotKProgressMap'}  # game -> the old app's data folder
NAMES = {'botw': 'BotW Progress Map', 'totk': 'TotK Progress Map'}
MARKERS = 'markers.json'
# what is copied besides the settings: TotK Progress Map's map tiles are drawn differently now, so it has none
FILES = {'botw': (MARKERS, 'assets'), 'totk': ()}
APP_KEYS = ('lan', 'lan_markers', 'update_check')  # settings of the whole app: the first old app's win
PARTIAL = '.copying'  # a copy in progress, renamed into place once whole


def adopt(data: Path, base: Path) -> list[str]:
    """Copy what the old apps in `base` kept into the data folder `data`, unless it has a config.json already. Says
    what was copied, for the log."""
    found = {game: base / name for game, name in OLD_APPS.items() if (base / name / 'config.json').is_file()}
    if (data / 'config.json').exists() or not found:
        return []
    cfg: dict = {'game': next(iter(found)), 'games': {}}
    notes = []
    for game, folder in found.items():
        old = load_config(folder / 'config.json')
        cfg['games'][game] = {k: v for k, v in old.items() if k in GAME_KEYS}
        cfg |= {k: old[k] for k in APP_KEYS if k in old and k not in cfg}
        notes.append(_copy_files(folder, game_dir(data, game), FILES[game]))
    save_config(data / 'config.json', cfg)
    return notes


def _copy_files(folder: Path, target: Path, names: tuple[str, ...]) -> str:
    copied = ['settings']
    for src, dst in ((folder / n, target / n) for n in names if (folder / n).exists() and not (target / n).exists()):
        try:
            _copy(src, dst)
        except OSError as e:
            return f'copied {", ".join(copied)} from {folder}; could not copy {src} ({e})'
        copied.append(src.name)
    return f'copied {", ".join(copied)} from {folder}'


def _copy(src: Path, dst: Path) -> None:
    """A file or folder copied whole or not at all: into a folder beside `dst` first, renamed once it's complete."""
    partial = dst.with_name(dst.name + PARTIAL)
    partial.parent.mkdir(parents=True, exist_ok=True)
    try:
        if src.is_dir():
            shutil.copytree(src, partial)
        else:
            shutil.copy2(src, partial)
        partial.rename(dst)
    except OSError:
        shutil.rmtree(partial, ignore_errors=True)
        raise


class OldApp:
    """The old app of one game, as Settings shows it: what it kept, what an import takes from it (its markers, added
    to these; its settings, for a game not set up here yet) and the markers an export gives it back."""

    def __init__(self, base: Path, game: str):
        self.name, self.folder = NAMES[game], base / OLD_APPS[game]
        self.has_markers = MARKERS in FILES[game]

    def status(self, settings: dict) -> dict:
        """`settings`: the game's settings here."""
        return {
            'name': self.name,
            'folder': str(self.folder),
            'found': self.folder.is_dir(),
            'markers': len(usermarkers.load(self.folder / MARKERS)) if self.has_markers else None,
            'settings': bool(self.settings_for(settings)),
        }

    def settings_for(self, settings: dict) -> dict:
        """The old app's settings to take, all of them; none once the game is set up here (`settings` has an install
        folder): the ones chosen here stay."""
        if settings.get('install_dir'):
            return {}
        old = load_config(self.folder / 'config.json')
        return {k: v for k, v in old.items() if k in GAME_KEYS} if old.get('install_dir') else {}

    def take_markers(self, markers: Path) -> int:
        """Add the old app's markers to these (kept in `markers`); says how many were added."""
        return usermarkers.merge(markers, usermarkers.load(self.folder / MARKERS)) if self.has_markers else 0

    def give_markers(self, markers: Path) -> int:
        """Add these markers to the old app's (its folder made when it isn't there); says how many were added."""
        return usermarkers.merge(self.folder / MARKERS, usermarkers.load(markers)) if self.has_markers else 0
