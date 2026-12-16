"""The app's entry point (the hyrule-progress command, python -m hyrule_progress, the packaged app): the core's
server with every game. Running from source, the page is built first if it changed (core/webbuild.py)."""

from .core import server, webbuild
from .games import all_games


def run() -> None:
    webbuild.from_source()
    server.run(all_games())
