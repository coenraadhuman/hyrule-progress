"""The app's routes on Starlette. Each is a function of the request's Context and its Call: the game viewed (another
device's own, by its cookie), the address's query and parameters and the body. Every request first passes the guard
(guard.py). A route answering from memory is async: it runs on Granian's event loop, where a route on a worker thread
costs a millisecond or more on a slow PC. One that may wait (a folder window, writing config.json, the game's control
port) is a plain function, run on a worker thread."""

import inspect
import json
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from functools import cached_property, partial
from typing import Any

from starlette import status
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import BaseRoute, Route, WebSocketRoute
from starlette.websockets import WebSocket

from ..view import GameView
from .context import ApiError, Context, viewed
from .guard import refuse, same_site

type Handler = Callable[[Context, Call], Any]  # answers a Json or another Response (async or not)
type SocketHandler = Callable[[WebSocket, Context, GameView], Awaitable[None]]


@dataclass(frozen=True)
class Call:
    """What a request asks with, besides who asks (the Context)."""

    view: GameView
    query: Mapping[str, str] = field(default_factory=dict)
    params: Mapping[str, Any] = field(default_factory=dict)  # the address's {parameters}
    raw: bytes = b''
    headers: Mapping[str, str] = field(default_factory=dict)  # the request's, names in lower case

    @cached_property
    def body(self) -> dict[str, Any]:
        """The JSON object a POST sent ({} for none); anything else is refused."""
        try:
            body = json.loads(self.raw) if self.raw else {}
        except ValueError as e:
            raise ApiError(400, 'bad request') from e
        if not isinstance(body, dict):
            raise ApiError(400, 'bad request')
        return body


class Routes:
    """A module's routes, matched in the order they were added."""

    def __init__(self) -> None:
        self.routes: list[BaseRoute] = []

    def get(self, path: str) -> Callable[[Handler], Handler]:
        return partial(self._add, path, 'GET')

    def post(self, path: str) -> Callable[[Handler], Handler]:
        return partial(self._add, path, 'POST')

    def websocket(self, path: str) -> Callable[[SocketHandler], SocketHandler]:
        def add(handler: SocketHandler) -> SocketHandler:
            self.routes.append(WebSocketRoute(path, _socket(handler)))
            return handler

        return add

    def _add(self, path: str, method: str, handler: Handler) -> Handler:
        self.routes.append(Route(path, _endpoint(handler), methods=[method]))
        return handler


def _endpoint(handler: Handler) -> Callable[[Request], Awaitable[Response]]:
    run = handler if inspect.iscoroutinefunction(handler) else partial(run_in_threadpool, handler)

    async def endpoint(request: Request) -> Response:
        c: Context = request.app.state.context
        refuse(request, c)
        raw = await request.body() if request.method == 'POST' else b''
        return await run(c, Call(viewed(request, c), request.query_params, request.path_params, raw, request.headers))

    return endpoint


def _socket(handler: SocketHandler) -> Callable[[WebSocket], Awaitable[None]]:
    async def endpoint(socket: WebSocket) -> None:
        if not same_site(socket):
            await socket.close(status.WS_1008_POLICY_VIOLATION)  # (before accepting it: the page sees it refused)
            return
        c: Context = socket.app.state.context
        await handler(socket, c, viewed(socket, c))

    return endpoint
