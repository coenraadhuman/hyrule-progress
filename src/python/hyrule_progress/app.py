"""The app's entry point (the hyrule-progress command, python -m hyrule_progress, the packaged app): the core's
server with every game. The log is set up first (core/applog.py); running from source, the page is then built if it
changed (core/webbuild.py)."""

from .core import server, webbuild
from .core.applog import start_log
from .core.paths import FROZEN, LOG
from .games import all_games


def run() -> None:
    start_log(FROZEN, LOG)
    webbuild.from_source()
    server.run(all_games())
