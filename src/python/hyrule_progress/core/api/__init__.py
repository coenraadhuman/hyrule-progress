"""The app's web routes (Starlette): what the page asks of this PC, and what a phone on the network may read.

Each module's routes (routing.Routes) are thin calls into the State and the Services around it (the window, the phone
view, the update check, the game launcher), passed in so tests can drive every route with made-up ones
(tests/python/hyrule_progress/api_client.py). Granian serves the app (core/embedded.py).
"""

from starlette.applications import Starlette

from ..state import State
from . import files, live, oldapps, push, saves, settings, setup, window
from .context import ApiError, Context, Services
from .guard import error_answers
from .routing import Call, Routes

__all__ = ['Services', 'make_app']

_rest = Routes()


@_rest.post('/{rest:path}')
async def _not_found(c: Context, call: Call) -> None:
    raise ApiError(404, 'not found')


def make_app(state: State, services: Services, remote: bool = False) -> Starlette:
    """The app for this PC, or with `remote` for other devices on the network: those only read, and save markers
    when the player allows it."""
    # (files last: it ends in the page's files)
    routers = [module.router for module in (setup, saves, window, settings, oldapps, live, push, files)]
    routes = [route for router in (*routers, _rest) for route in router.routes]
    errors = error_answers((OSError, *(e for game in state.games.values() for e in game.save_errors)))
    app = Starlette(routes=routes, exception_handlers=errors)
    app.state.context = Context(state, services, remote)
    return app
