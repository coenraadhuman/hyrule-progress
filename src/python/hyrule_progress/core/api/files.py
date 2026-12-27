"""Files: the built map data and the page's own files (core/web, built from src/web, each game's part in
core/web/games/<id>). Granian serves /assets/<game id>/ itself (core/embedded.py); the route here is the same for any
other server, and tests."""

import mimetypes
from pathlib import Path

from starlette.responses import Response

from ..config import game_dir
from ..paths import VERSION, WEB
from ..served import Served
from ..state import State
from .context import ApiError, Context, Json
from .routing import Call, Routes

# The types of the files the page loads, fixed here instead of guessed: mimetypes asks the Windows registry,
# which often doesn't know .webp (and Python only knows it from 3.13 on), so the map tiles were sent as
# application/octet-stream. Download managers such as IDM then take each tile for a file download.
CONTENT_TYPES = {
    '.html': 'text/html; charset=utf-8',
    '.js': 'text/javascript; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.json': 'application/json',
    '.webp': 'image/webp',
    '.png': 'image/png',
    '.svg': 'image/svg+xml',
    '.jpg': 'image/jpeg',
    '.ico': 'image/x-icon',
}
CACHED = 'max-age=86400'  # the built files: a game's /assets/<id>/ change only with a rebuild (and a new version)
FRESH = 'no-cache'  # the page and the lists: asked again, answered from the browser's copy while unchanged
SERVED = Served(VERSION)
LISTS = {'quests': 'quest list not built', 'outfits': 'outfit list not built'}

router = Routes()


def asset_file(state, rel, view):
    """A built file: /assets/<game id>/... (cached by the browser per game), or the viewed game's /assets/..."""
    game_id, _, rest = rel.partition('/')
    if game_id in state.games:
        return game_dir(state.data, game_id) / 'assets' / rest
    return view.assets / rel


def static_folders(state: State) -> dict[str, Path]:
    """The folders Granian serves itself, by route: each game's built files (map tiles, icons, photos)."""
    return {f'/assets/{game_id}': game_dir(state.data, game_id) / 'assets' for game_id in state.games}


def web_file(game, rel):
    """A file of the page: the game's own (core/web/games/<id>: game.js, its icons) before the core's."""
    own = game.web / rel
    return own if own.is_file() else WEB / rel


def servable(path: Path, bases: tuple[Path, ...]) -> Path | None:
    """`path` when it is a file under one of `bases`. Compared without resolving: on some setups (a redirected or
    junctioned AppData, e.g. when started from a packaged app) resolve() maps the file somewhere else than the
    folder, and every asset would answer 404."""
    path = path.absolute()
    inside = any(path.is_relative_to(base.absolute()) for base in bases)
    return path if '..' not in path.parts and inside and path.is_file() else None


def _file(c: Context, call: Call, path: Path, cache: str = FRESH) -> Response:
    found = servable(path, (WEB, call.view.game.web, c.state.data / 'games'))
    if found is None:
        raise ApiError(404, 'not found')
    kind = CONTENT_TYPES.get(found.suffix.lower()) or mimetypes.guess_type(found.name)[0] or 'application/octet-stream'
    # read whole, as the files are small (the big ones, the tiles, Granian serves itself): streaming them through
    # worker threads took longer than the reading
    answer = SERVED.answer(found, call.headers, cache)
    return Response(answer.body, answer.status, answer.headers, kind)


@router.get('/data/map_data.json')
async def map_data(c: Context, call: Call) -> Response:
    return _file(c, call, call.view.assets / 'map_data.json')


@router.get('/data/{name}.json')
async def built_list(c: Context, call: Call) -> Response:
    name, v = call.params['name'], call.view
    if name not in LISTS:
        raise ApiError(404, 'not found')
    if getattr(v.built, name) is None:
        return Json({'error': LISTS[name]}, 404)
    return _file(c, call, v.assets / f'{name}.json')


@router.get('/assets/{rel:path}')
async def built_file(c: Context, call: Call) -> Response:
    return _file(c, call, asset_file(c.state, call.params['rel'], call.view), CACHED)


@router.get('/')
@router.get('/index.html')
async def page(c: Context, call: Call) -> Response:
    return _file(c, call, WEB / 'index.html')


@router.get('/{rel:path}')
async def page_file(c: Context, call: Call) -> Response:
    return _file(c, call, web_file(call.view.game, call.params['rel']))
