"""One package per game: reading its saves and building the map data from its own game files, behind the core's
Game (core/game.py)."""

from ..core.game import Game


def all_games() -> dict[str, Game]:
    """Every game the app shows, in the order the game switch lists them."""
    from .botw.game import BotW
    from .totk.game import TotK

    return {g.id: g for g in (BotW(), TotK())}
