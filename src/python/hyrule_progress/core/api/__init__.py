"""The app's web routes (FastAPI): what the page asks of this PC, and what a phone on the network may read.

The routes that answer from memory, or from what Saves keeps while no save changed, are async: they run on Granian's
event loop, where a route on a worker thread costs a millisecond or more on a slow PC. Those that may wait (a folder
window, writing config.json, the game's control port) are plain functions, which FastAPI runs on a worker thread.

The routes are thin calls into the State and the Services around it (the window, the phone view, the update check,
the game launcher), passed in so tests can drive every route with made-up ones
(tests/python/hyrule_progress/api_client.py). Granian serves the app (core/embedded.py).
"""

from typing import Any

from fastapi import Depends, FastAPI

from ..state import State
from . import files, live, oldapps, push, saves, settings, setup, window
from .context import ApiError, Context, Services
from .guard import answer_errors, guard

__all__ = ['Services', 'make_app']


def make_app(state: State, services: Services, remote: bool = False) -> FastAPI:
    """The app for this PC, or with `remote` for other devices on the network: those only read, and save markers
    when the player allows it."""
    app = FastAPI(dependencies=[Depends(guard)], openapi_url=None, docs_url=None, redoc_url=None)
    app.state.context = Context(state, services, remote)
    # (files last: it ends in the page's files)
    for module in (setup, saves, window, settings, oldapps, live, push, files):
        app.include_router(module.router)
    app.add_api_route('/{rest:path}', _not_found, methods=['POST'])
    answer_errors(app, (OSError, *(e for game in state.games.values() for e in game.save_errors)))
    return app


def _not_found(rest: str) -> Any:
    raise ApiError(404, 'not found')
