"""The two apps Hyrule Progress is made from, BotW Progress Map and TotK Progress Map, kept their data in folders of
their own beside Hyrule Progress's (BotWProgressMap, TotKProgressMap). On first start, before Hyrule Progress has
settings of its own, it copies each game's settings from them, and from BotW Progress Map its markers and built data
(its map tiles still fit; the map data is brought up to date). Their folders stay as they were, so going back to
either app loses nothing."""

import shutil
from pathlib import Path

from .config import GAME_KEYS, game_dir, load_config, save_config

OLD_APPS = {'botw': 'BotWProgressMap', 'totk': 'TotKProgressMap'}  # game -> the old app's data folder
# what is copied besides the settings: TotK Progress Map's map tiles are drawn differently now, so it has none
FILES = {'botw': ('markers.json', 'assets'), 'totk': ()}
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
