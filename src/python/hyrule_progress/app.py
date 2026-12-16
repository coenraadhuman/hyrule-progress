"""The app's entry point (the hyrule-progress command, python -m hyrule_progress, the packaged app): the core's
server with every game."""

from .core import server
from .games import all_games


def run() -> None:
    server.run(all_games())
