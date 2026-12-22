"""Granian serving an app and a folder from a thread of its own, on this PC's loopback address only."""

import socket
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route

from hyrule_progress.core.embedded import EmbeddedServer

HOST = '127.0.0.1'


def free_port() -> int:
    with socket.socket() as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


def get(url: str) -> tuple[int, dict[str, str], bytes]:
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


@pytest.fixture
def app() -> Starlette:
    async def ping(request: object) -> JSONResponse:
        return JSONResponse({'ok': True})

    return Starlette(routes=[Route('/api/ping', ping)])


@pytest.fixture
def tiles(tmp_path: Path) -> Path:
    (tmp_path / 'tiles').mkdir()
    (tmp_path / 'tiles' / 'a.webp').write_bytes(b'RIFF made up')
    return tmp_path


@pytest.fixture
def server(app: Starlette, tiles: Path) -> Iterator[EmbeddedServer]:
    srv = EmbeddedServer(app, HOST, free_port(), {'/assets/botw': tiles})
    srv.start()
    yield srv
    srv.stop()


def test_it_serves_the_app(server: EmbeddedServer):
    status, _, body = get(f'http://{HOST}:{server.port}/api/ping')

    assert (status, body) == (200, b'{"ok":true}')


def test_it_serves_the_folders_itself_with_their_type_and_a_days_cache(server: EmbeddedServer):
    status, headers, body = get(f'http://{HOST}:{server.port}/assets/botw/tiles/a.webp')

    assert (status, body) == (200, b'RIFF made up')
    assert (headers['content-type'], headers['cache-control']) == ('image/webp', 'max-age=86400')


def test_a_file_that_isnt_there_is_not_found(server: EmbeddedServer):
    assert get(f'http://{HOST}:{server.port}/assets/botw/tiles/b.webp')[0] == 404


def test_stop_ends_its_thread(app: Starlette):
    srv = EmbeddedServer(app, HOST, free_port(), {})
    srv.start()

    srv.stop()

    assert not srv.running()
    with pytest.raises(OSError):
        get(f'http://{HOST}:{srv.port}/api/ping')


def test_waiting_ends_once_it_has_stopped(app: Starlette):
    srv = EmbeddedServer(app, HOST, free_port(), {})
    srv.start()
    srv.stop()

    srv.wait()

    assert not srv.running()


def test_ctrl_c_while_waiting_stops_it(app: Starlette, monkeypatch):
    srv = EmbeddedServer(app, HOST, free_port(), {})
    srv.start()

    join = srv.thread.join

    def interrupted_once(timeout: float) -> None:
        monkeypatch.setattr(srv.thread, 'join', join)
        raise KeyboardInterrupt

    monkeypatch.setattr(srv.thread, 'join', interrupted_once)

    srv.wait()

    assert not srv.running()


def test_stopping_twice_is_fine(app: Starlette):
    srv = EmbeddedServer(app, HOST, free_port(), {})
    srv.start()
    srv.stop()

    srv.stop()

    assert not srv.running()


def test_a_port_in_use_is_an_os_error(app: Starlette):
    with socket.socket() as taken:
        taken.bind((HOST, 0))
        taken.listen()
        srv = EmbeddedServer(app, HOST, taken.getsockname()[1], {})

        with pytest.raises(OSError):  # (Linux: address in use; Windows may say access denied, os error 10013)
            srv.start()
    assert not srv.running()
