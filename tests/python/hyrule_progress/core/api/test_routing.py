"""The app's routes on Starlette: a route is a function of the Context and the Call (the game viewed, the address's
query and parameters, the body); a plain function runs on a worker thread, an async one on the event loop."""

import threading
from pathlib import Path

from api_client import make
from starlette.applications import Starlette
from starlette.testclient import TestClient

from hyrule_progress.core.api.context import Context, Json
from hyrule_progress.core.api.routing import Call, Routes
from hyrule_progress.core.game import Game

CSRF = {'X-Hyrule-Progress': '1'}


def client(tmp_path: Path, games: dict[str, Game], routes: Routes) -> TestClient:
    made = make(tmp_path, games)
    app = Starlette(routes=routes.routes)
    app.state.context = Context(made.state, made.services(), remote=False)
    return TestClient(app)


def test_a_plain_route_runs_on_a_worker_thread_and_an_async_one_on_the_loop(tmp_path: Path, games: dict[str, Game]):
    routes, threads = Routes(), {}

    @routes.get('/plain')
    def plain(c: Context, call: Call) -> Json:
        threads['plain'] = threading.get_ident()
        return Json({})

    @routes.get('/async')
    async def on_loop(c: Context, call: Call) -> Json:
        threads['async'] = threading.get_ident()
        return Json({})

    with client(tmp_path, games, routes) as app:
        app.get('/plain')
        app.get('/async')

    assert len(threads) == 2 and threads['plain'] != threads['async']


def test_a_route_gets_the_query_its_parameters_and_the_body(tmp_path: Path, games: dict[str, Game]):
    routes = Routes()

    @routes.post('/echo/{name}.json')
    def echo(c: Context, call: Call) -> Json:
        return Json({'game': call.view.game.id, 'q': call.query.get('q'), **call.params, **call.body})

    r = client(tmp_path, games, routes).post('/echo/tiles.json?q=1', json={'a': 2}, headers=CSRF)

    assert r.json() == {'game': 'botw', 'q': '1', 'name': 'tiles', 'a': 2}
