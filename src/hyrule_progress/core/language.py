"""The language of a game's names and quests: the one picked in Settings (a game's `lang` setting), or else the one
the PC port shows the game in ('auto')."""

from typing import Any

from .game import Game

AUTO = 'auto'


def _picked(game: Game, settings: dict) -> str | None:
    chosen = settings.get('lang')
    return chosen if chosen in game.languages else None


def _pc_port(game: Game, install: dict[str, Any] | None) -> str:
    return game.game_language((install or {}).get('path'))


def effective(game: Game, settings: dict, install: dict[str, Any] | None) -> str:
    return _picked(game, settings) or _pc_port(game, install)


def info(game: Game, settings: dict, install: dict[str, Any] | None, built: str | None) -> dict[str, Any]:
    """What the Settings page shows: the pick, the PC port's language, the one used and the one last built in."""
    return {
        'setting': _picked(game, settings) or AUTO,
        'game': _pc_port(game, install),
        'effective': effective(game, settings, install),
        'built': built,
        'options': [[code, name] for code, name in game.languages.items()],
    }


def choose(game: Game, settings: dict, lang: str) -> None:
    """Keep `lang` in the game's settings, or forget the pick for 'auto'."""
    if lang == AUTO:
        settings.pop('lang', None)
    elif lang in game.languages:
        settings['lang'] = lang
    else:
        raise ValueError('Unknown language.')
