"""What every request goes through before its route: other websites can't drive this local app, other devices
(the phone view) only read and save markers when allowed, and errors come back as {'error': ...}."""

from typing import cast
from urllib.parse import urlsplit

from fastapi import FastAPI, Request, WebSocketException, status
from fastapi.requests import HTTPConnection

from .context import ApiError, Ctx, Json

CSRF_HEADER = 'X-Hyrule-Progress'  # POSTs must carry it, so other websites can't drive this local app
# Phones and other devices on the network only read: the page, the map data, the progress and these.
REMOTE_READS = frozenset(
    {
        '/api/ping',
        '/api/setup',
        '/api/slots',
        '/api/progress',
        '/api/prefs',
        '/api/i18n',
        '/api/live',
        '/api/markers',
        '/api/games',
    }
)
ELSEWHERE = 'not available on other devices'


def markers_editable(remote, cfg):
    """May this page add, edit and delete the player's own markers? Always on this device; on other devices (the
    network view) only when Settings -> Open on your phone -> 'Other devices can add and edit my markers' is on."""
    return not remote or cfg.get('lan_markers') is True


def post_allowed(path, remote, cfg):
    """May a request change something? Everything from this device; from other devices only the markers, and only
    with that switch on: settings, setup, Play, teleport and the rest stay on this device."""
    return not remote or (path == '/api/markers' and markers_editable(remote, cfg))


def remote_get_allowed(path: str) -> bool:
    return not path.startswith('/api/') or path in REMOTE_READS


def same_site(connection: HTTPConnection) -> bool:
    """Was it opened by a page this server served? Browsers let any website open a WebSocket to any address and
    don't keep its answers from it, as they do for fetch: they only say in Origin where the page came from."""
    origin = connection.headers.get('origin')
    return origin is not None and urlsplit(origin).netloc == connection.headers.get('host')


async def guard(connection: HTTPConnection, c: Ctx) -> None:
    """Refuses a request or WebSocket this device or website may not open (every route depends on it)."""
    if connection.scope['type'] == 'websocket':
        if not same_site(connection):
            raise WebSocketException(status.WS_1008_POLICY_VIOLATION)
        return
    request = cast(Request, connection)
    path = request.url.path
    if request.method != 'POST':
        if c.remote and not remote_get_allowed(path):
            raise ApiError(403, ELSEWHERE)
        return
    if not post_allowed(path, c.remote, c.state.cfg):
        raise ApiError(403, ELSEWHERE)
    if request.headers.get(CSRF_HEADER) != '1':
        raise ApiError(403, 'forbidden')


def answer_errors(app: FastAPI, server_errors: tuple[type[Exception], ...]) -> None:
    """ApiError as it says; a ValueError is a refused change (400) or, on a read, a server error like the
    `server_errors` (reading a file, a save that can't be read): 500 with the message."""

    async def api_error(request: Request, e: Exception) -> Json:
        refused = cast(ApiError, e)  # (registered for ApiError only)
        return Json(refused.body, refused.status)

    async def value_error(request: Request, e: Exception) -> Json:
        return Json({'error': str(e)}, 400 if request.method == 'POST' else 500)

    async def server_error(request: Request, e: Exception) -> Json:
        return Json({'error': str(e)}, 500)

    app.add_exception_handler(ApiError, api_error)
    app.add_exception_handler(ValueError, value_error)
    for error in server_errors:
        app.add_exception_handler(error, server_error)
