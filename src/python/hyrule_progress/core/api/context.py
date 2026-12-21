"""What every route gets: the app's State, the parts of the app around the map it may ask (Services), and whether
the request comes from another device (the phone view's listener)."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Protocol

from fastapi import Depends, Request
from fastapi.requests import HTTPConnection
from fastapi.responses import JSONResponse

from ..state import State
from ..view import GameView

GAME_COOKIE = 'hyrule_game'  # the game another device looks at (the phone view picks its own)


class Window(Protocol):
    """The page's window (appwindow.AppWindow): the app's own, or the browser."""

    mode: str
    view: str
    window: Any

    def focus(self) -> None: ...

    def set_view(self, view: Any, state: State) -> str: ...


class Lan(Protocol):
    """The phone view's listener (lan.Lan)."""

    def status(self) -> dict[str, Any]: ...

    def set_enabled(self, state: State, enabled: bool) -> dict[str, Any]: ...


class Updates(Protocol):
    """The check for a newer release (updates.Updates)."""

    def status(self, state: State) -> dict[str, Any]: ...

    def set_enabled(self, state: State, on: bool) -> dict[str, Any]: ...


class Launcher(Protocol):
    """Starting the game with its live position on (launcher.Launcher)."""

    def status(self, state: State) -> dict[str, Any]: ...

    def choose(self, state: State) -> dict[str, Any]: ...

    def start(self, state: State) -> dict[str, Any]: ...


@dataclass(frozen=True)
class Services:
    window: Window
    lan: Lan
    updates: Updates
    launcher: Launcher
    pick_folder: Callable[[str | None, str], str | None]  # the system's folder window: (start folder, game exe)
    quit: Callable[[], None]
    open_browser: Callable[[], None]  # the app's address in the browser
    old_apps: Path | None = None  # the folder BotW and TotK Progress Map kept their data in: none from source


@dataclass(frozen=True)
class Context:
    state: State
    services: Services
    remote: bool  # another device on the network (read-only, markers when allowed)


async def _context(connection: HTTPConnection) -> Context:  # (a request or a WebSocket)
    return connection.app.state.context


Ctx = Annotated[Context, Depends(_context)]


async def _view(connection: HTTPConnection) -> GameView:
    """The game a request reads: the one this PC shows, or for another device the one its cookie names."""
    c: Context = connection.app.state.context
    return c.state.view_for(connection.cookies.get(GAME_COOKIE)) if c.remote else c.state.view


Viewed = Annotated[GameView, Depends(_view)]


class ApiError(Exception):
    """An answer other than 200: {'error': message, **extra}."""

    def __init__(self, status: int, message: str, **extra: Any):
        super().__init__(message)
        self.status = status
        self.body = {'error': message, **extra}


async def _json_body(request: Request) -> dict[str, Any]:
    raw = await request.body()
    try:
        body = json.loads(raw) if raw else {}
    except ValueError as e:
        raise ApiError(400, 'bad request') from e
    if not isinstance(body, dict):
        raise ApiError(400, 'bad request')
    return body


Body = Annotated[dict[str, Any], Depends(_json_body)]


class Json(JSONResponse):
    """An answer of the app's own: never cached (it changes with the saves and the settings)."""

    def __init__(self, content: Any, status_code: int = 200):
        super().__init__(content, status_code, headers={'Cache-Control': 'no-store'})
