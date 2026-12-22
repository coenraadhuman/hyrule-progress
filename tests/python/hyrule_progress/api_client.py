"""The web app's routes, driven with Starlette's TestClient over a State of made-up games, with fakes for the window,
the phone view, the update check and the game launcher (the server's own ones open windows, sockets and processes)."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fake_games import FakeBotW, SyncState, install
from starlette.testclient import TestClient

from hyrule_progress.core.api import Services, make_app
from hyrule_progress.core.game import Game

CSRF = {'X-Hyrule-Progress': '1'}


@dataclass
class FakeWindow:
    mode: str = 'browser'
    view: str = 'normal'
    window: Any = None
    focused: int = 0

    def focus(self) -> None:
        self.focused += 1

    def set_view(self, view: str, state: Any) -> str:
        if view not in ('mini', 'normal'):
            raise ValueError('mode must be mini or normal')
        self.view = view
        return view


@dataclass
class FakeLan:
    enabled: bool = False

    def status(self) -> dict[str, Any]:
        return {'enabled': self.enabled, 'url': 'http://lan/' if self.enabled else None, 'error': None}

    def set_enabled(self, state: Any, enabled: bool) -> dict[str, Any]:
        self.enabled = enabled
        return self.status()


@dataclass
class FakeUpdates:
    enabled: bool = True

    def status(self, state: Any) -> dict[str, Any]:
        return {'enabled': self.enabled, 'newer': False}

    def set_enabled(self, state: Any, on: bool) -> dict[str, Any]:
        self.enabled = on
        return self.status(state)


@dataclass
class FakeLauncher:
    started: int = 0
    refuse: str | None = None

    def status(self, state: Any) -> dict[str, Any]:
        return {'exe': None, 'started': self.started > 0}

    def choose(self, state: Any) -> dict[str, Any]:
        return {**self.status(state), 'chosen': True}

    def start(self, state: Any) -> dict[str, Any]:
        if self.refuse:
            raise ValueError(self.refuse)
        self.started += 1
        return self.status(state)


@dataclass
class FakeLive:
    x: float = 1.0
    port: int = 7777
    teleports: list[tuple[Any, Any, Any]] = field(default_factory=list)

    def status(self) -> dict[str, Any]:
        return {'live': True, 'x': self.x, 'y': 2.0, 'z': 3.0}

    def teleport(self, x: Any, y: Any, z: Any) -> dict[str, Any]:
        self.teleports.append((x, y, z))
        return {'ok': True}


class LiveBotW(FakeBotW):
    """A game whose PC port says where Link is."""

    def __init__(self) -> None:
        super().__init__()
        self.position = FakeLive()

    def live_position(self, settings: dict[str, Any]) -> FakeLive:
        return self.position


@dataclass
class Calls:
    """What the routes asked of the app around them."""

    picked: list[tuple[str | None, str]] = field(default_factory=list)
    pick: str | None = None
    quits: int = 0
    browsers: int = 0

    def pick_folder(self, initial: str | None, exe: str) -> str | None:
        self.picked.append((initial, exe))
        return self.pick

    def quit(self) -> None:
        self.quits += 1

    def open_browser(self) -> None:
        self.browsers += 1


@dataclass
class App:
    """A made-up app: its State, the fakes around it and a client for this PC and one for another device."""

    tmp: Path
    state: SyncState
    window: FakeWindow = field(default_factory=FakeWindow)
    lan: FakeLan = field(default_factory=FakeLan)
    updates: FakeUpdates = field(default_factory=FakeUpdates)
    launcher: FakeLauncher = field(default_factory=FakeLauncher)
    calls: Calls = field(default_factory=Calls)
    old_apps: Path | None = None  # the folder the old apps' data folders are in (packaged app only)

    def services(self) -> Services:
        return Services(
            window=self.window,
            lan=self.lan,
            updates=self.updates,
            launcher=self.launcher,
            pick_folder=self.calls.pick_folder,
            quit=self.calls.quit,
            open_browser=self.calls.open_browser,
            old_apps=self.old_apps,
        )

    @property
    def local(self) -> TestClient:
        return TestClient(make_app(self.state, self.services()))

    @property
    def remote(self) -> TestClient:
        return TestClient(make_app(self.state, self.services(), remote=True))

    def post(self, path: str, body: Any = None, client: TestClient | None = None):
        return (client or self.local).post(path, json={} if body is None else body, headers=CSRF)

    def set_up(self, game_id: str = 'botw', slots: dict[int, dict] | None = None) -> Path:
        folder = install(self.tmp, game_id, slots)
        self.state.start_setup(str(folder))
        return folder


def make(tmp_path: Path, games: dict[str, Game]) -> App:
    return App(tmp_path, SyncState(games, tmp_path / 'data'))
