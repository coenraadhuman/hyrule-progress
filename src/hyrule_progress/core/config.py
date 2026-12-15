"""Settings (config.json) and the folder each game keeps its data in.

config.json holds the app's own settings at the top (LAN sharing, the update check) and, under `games`, each game's:
its install folder, the language of its names and quests, the page's view settings, and so on. `game` is the one
shown. Each game's built data and markers are in games/<id>/ in the data folder."""

import json
from pathlib import Path

from . import jsonfile

# The app showed only Breath of the Wild up to 1.0.0 (as BotW Progress Map): its settings were at the top of
# config.json, and its data and markers straight in the data folder.
OLD_GAME = 'botw'
OLD_GAME_NAME = 'Breath of the Wild'
GAME_KEYS = frozenset({'install_dir', 'lang', 'ui', 'game_exe', 'savagewind_control_port'})
OLD_DATA = ('assets', 'markers.json')


def migrate(cfg: dict) -> dict:
    """The config with a BotW-only version's game settings moved under games.botw; any other config as it is."""
    old = {k: v for k, v in cfg.items() if k in GAME_KEYS}
    if not old or 'games' in cfg:
        return cfg
    rest = {k: v for k, v in cfg.items() if k not in GAME_KEYS}
    return {'game': OLD_GAME, 'games': {OLD_GAME: old}, **rest}


def load_config(path: Path) -> dict:
    return jsonfile.read(path) or {}


def save_config(path: Path, cfg: dict) -> None:
    """Indented, for a player who opens it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2), encoding='utf-8')


def game_settings(cfg: dict, game_id: str) -> dict:
    """One game's settings, kept in (and changed through) the config."""
    return cfg.setdefault('games', {}).setdefault(game_id, {})


def set_up(cfg: dict, game_id: str) -> bool:
    """An install folder is kept for the game."""
    return bool(((cfg.get('games') or {}).get(game_id) or {}).get('install_dir'))


def game_dir(data: Path, game_id: str) -> Path:
    return data / 'games' / game_id


def move_old_data(data: Path) -> str:
    """Move the data and markers a BotW-only version kept in the data folder into BotW's game folder. Says what
    happened, for the log; when the move fails, the old files stay where they were."""
    target = game_dir(data, OLD_GAME)
    found = [name for name in OLD_DATA if (data / name).exists()]
    if target.exists() or not found:
        return ''
    moved = []
    try:
        target.mkdir(parents=True)
        for name in found:
            (data / name).rename(target / name)
            moved.append(name)
    except OSError as e:
        _put_back(data, target, moved)
        return f'could not move the {OLD_GAME_NAME} data to {target} ({e})'
    return f'moved the {OLD_GAME_NAME} data to {target}'


def _put_back(data: Path, target: Path, moved: list[str]) -> None:
    """Undo a move cut short, so the next start tries again from where it was."""
    for name in moved:
        (target / name).rename(data / name)
    if target.is_dir():
        target.rmdir()
