"""What the page shows, pushed as it changes over one WebSocket per page (/ws), instead of the page asking on timers.

The page says what it watches in the address as it connects (/ws?slot=0&live=1), then whenever that changes in a
message: {"slot": "latest" or a slot, "live": true or false}. The server sends only what changed since its last
message, each as {"type": ..., **fields}:

- job: the setup or upgrade job (running, progress, message, done, error)
- setup: the app isn't set up yet (once)
- slots: the save slots and the latest one, when a save file changes
- progress: the progress in the watched slot, when it changes
- live: Link's position, while watched in a game whose PC port reports it, when it changes
- error: the watched save can't be read (once, until it can)

Watch works out what changed; the route is a loop that sends it, then waits: for the page, for a change
(core/changes.py: a save written, the setup job moving on) and, only while the live position is watched in a game
that reports it, for the next look at it (the game answers only when asked: 4 times a second).
"""

import asyncio
import json
from collections.abc import Mapping
from contextlib import suppress
from typing import Any

from starlette.concurrency import run_in_threadpool
from starlette.websockets import WebSocket, WebSocketDisconnect

from ..state import State
from ..view import GameView
from .context import Context
from .routing import Routes

LIVE_S = 0.25  # while the live position is watched (the game is asked as often, games/botw/livegame.py)
OTHER_GAME_S = 5.0  # another device's game this PC doesn't show: its save folder isn't watched, so look this often
POSITION = ('live', 'in_world', 'reason', 'x', 'y', 'z', 'heading')  # what a live message changes with

router = Routes()


class Watch:
    """What one page watches, and what it was sent last; `view`: the game another device looks at (None: the game
    this PC shows, whichever it is)."""

    def __init__(self, state: State, view: GameView | None = None):
        self.state = state
        self.view = view
        self.slot = 'latest'
        self.live = False
        self.sent: dict[str, Any] = {}  # type: what it was sent with (compared to send only changes)
        self.job: dict[str, Any] = {}

    def start(self, query: Mapping[str, str]) -> None:
        """What the page watches as it connects, from the address (/ws?slot=0&live=1)."""
        self.slot = query.get('slot', self.slot)
        self.live = query.get('live') == '1'

    def ask(self, text: str) -> None:
        """A message from the page; anything but a watch is ignored."""
        try:
            asked = json.loads(text)
        except ValueError:
            return
        if not isinstance(asked, dict):
            return
        slot, live = asked.get('slot', self.slot), asked.get('live', self.live)
        if isinstance(slot, str | int) and not isinstance(slot, bool):
            self.slot = str(slot)
        if isinstance(live, bool):
            self.live = live
        if not self.live:
            self.sent.pop('live', None)  # (the page forgets where Link is: tell it again once it watches)

    def _viewed(self) -> GameView:
        return self.view or self.state.view

    def _shows_link(self) -> bool:
        """Link's position is sent for the game this PC shows, when its port reports it and the page watches it."""
        return self.live and self._viewed() is self.state.view and self.state.view.live is not None

    def interval(self) -> float | None:
        """How long to wait for a change before looking again (None: wait for one)."""
        if self._shows_link():
            return LIVE_S
        return OTHER_GAME_S if self._viewed() is not self.state.view else None

    def changes(self) -> list[dict[str, Any]]:
        """The messages for what changed since the last call (it may read a save that changed: call off the loop)."""
        out: list[dict[str, Any]] = []
        state = self.state
        job = dict(state.job)
        self._send(out, 'job', job, (id(state.job), job))  # (each job is a new dict: one may end as the last did)
        self.job = state.job  # keeps the one it was sent alive, so a new one never gets its id
        view = self._viewed()
        if not view.ready():
            self._send(out, 'setup', {}, True)
            return out
        try:
            self._saves(out)
        except (ValueError, OSError, *view.game.save_errors) as e:
            self._send(out, 'error', {'error': str(e)}, str(e))
            self.sent.pop('progress', None)  # (the page shows the error instead: send the progress again once it reads)
        live = state.view.live
        if self._shows_link() and live:
            position = live.status()
            self._send(out, 'live', position, tuple(position.get(k) for k in POSITION))
        return out

    def _saves(self, out: list[dict[str, Any]]) -> None:
        saves = self._viewed().saves
        listing = saves.known_listing() or saves.listing()
        self._send(out, 'slots', listing, listing)
        progress = saves.known_progress(self.slot) or saves.progress_of(self.slot)
        if progress is None:
            raise ValueError('no readable save yet')
        self._send(out, 'progress', progress, (self.slot, progress['slot'], progress['mtime']))
        self.sent.pop('error', None)

    def _send(self, out: list[dict[str, Any]], kind: str, body: dict[str, Any], key: Any) -> None:
        if kind in self.sent and self.sent[kind] == key:
            return
        self.sent[kind] = key
        out.append({'type': kind, **body})


@router.websocket('/ws')
async def push(socket: WebSocket, c: Context, v: GameView) -> None:
    await socket.accept()
    watch = Watch(c.state, v if c.remote else None)
    watch.start(socket.query_params)
    with c.state.changes.subscribe() as changed, suppress(WebSocketDisconnect):
        await _serve(socket, watch, changed)


async def _serve(socket: WebSocket, watch: Watch, changed: asyncio.Event) -> None:
    """Sends what changed, then waits; until the page has gone."""
    asked = asyncio.ensure_future(socket.receive_text())
    try:
        while True:
            changed.clear()  # (before looking: a change while it looks wakes it again)
            for message in await run_in_threadpool(watch.changes):
                await socket.send_json(message)
            if await _page_spoke(asked, changed, watch.interval()):
                watch.ask(asked.result())  # (raises WebSocketDisconnect once the page has gone)
                asked = asyncio.ensure_future(socket.receive_text())
    finally:
        asked.cancel()


async def _page_spoke(asked: asyncio.Future[str], changed: asyncio.Event, timeout: float | None) -> bool:
    """Waits for the page, a change or the timeout; True if the page sent something (or went)."""
    woken = asyncio.ensure_future(changed.wait())
    done, _ = await asyncio.wait({asked, woken}, timeout=timeout, return_when=asyncio.FIRST_COMPLETED)
    woken.cancel()
    return asked in done
