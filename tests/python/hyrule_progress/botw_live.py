"""A made-up Savage Wind for core/livegame.py: its socket and answers, a clock that only moves when told, and a
LiveGame connecting to them."""

import json
from collections.abc import Callable
from typing import Any

from hyrule_progress.core.livegame import LiveGame
from hyrule_progress.core.livereply import Control, Dialect
from hyrule_progress.games.botw.install import SAVAGE_WIND

PORT = 7777


def pos(x: float) -> bytes:
    return json.dumps({'ok': True, 'data': {'x': x, 'y': 2, 'z': 3, 'place': 'swr:1'}}).encode() + b'\n'


class FakeClock:
    def __init__(self) -> None:
        self.t = 100.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.t

    def now_ms(self) -> int:
        return 5000

    def sleep(self, s: float) -> None:
        self.sleeps.append(round(s, 3))
        self.t += s


class FakeSocket:
    """Gives its chunks in turn (a callable is called for one; an error is raised), then b'' as if closed."""

    def __init__(self, *chunks: bytes | Callable[[], bytes] | Exception) -> None:
        self.chunks = list(chunks)
        self.sent: list[bytes] = []
        self.closed = False

    def sendall(self, data: bytes) -> None:
        self.sent.append(data)

    def settimeout(self, s: float) -> None:
        assert s > 0

    def recv(self, size: int) -> bytes:
        chunk = self.chunks.pop(0) if self.chunks else b''
        if isinstance(chunk, Exception):
            raise chunk
        return chunk if isinstance(chunk, bytes) else chunk()

    def close(self) -> None:
        self.closed = True


class Game:
    """A LiveGame on a made-up clock, connecting to the made-up sockets in turn, then refused."""

    def __init__(self, *sockets: FakeSocket, speaks: Dialect = SAVAGE_WIND) -> None:
        self.sockets = list(sockets)
        self.clock = FakeClock()
        self.connected: list[tuple[int, float]] = []
        self.live = LiveGame(Control(speaks, PORT), self.connect, self.clock)
        self.seen: list[dict[str, Any]] = []

    def connect(self, port: int, timeout: float) -> FakeSocket:
        self.connected.append((port, timeout))
        if not self.sockets:
            raise ConnectionRefusedError('refused')
        return self.sockets.pop(0)

    def look(self, later_s: float = 0.0) -> Callable[[], bytes]:
        """A chunk that, when the game is asked, looks at what /api/live says (later_s on), then is closed."""

        def look() -> bytes:
            self.clock.t += later_s
            self.seen.append(self.live.status())
            return b''

        return look
