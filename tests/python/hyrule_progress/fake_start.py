"""A made-up world for core/server.py's start-up: its web server, the file watcher, another copy of the app on a
port, the window, the phone view, the update check and the app's state. Nothing listens and no window opens."""

from types import SimpleNamespace
from typing import Any, ClassVar


class Server:
    """EmbeddedServer: `taken` ports refuse it; it notes being waited on and stopped."""

    taken: ClassVar[set[int]] = set()
    made: ClassVar[list[Server]] = []

    def __init__(self, app: Any, host: str, port: int, folders: Any) -> None:
        self.app, self.host, self.port = app, host, port
        self.done: list[str] = []
        Server.made.append(self)

    def start(self) -> None:
        if self.port in Server.taken:
            raise OSError('address in use')
        self.done.append('start')

    def wait(self) -> None:
        self.done.append('wait')

    def stop(self) -> None:
        self.done.append('stop')


class Watch:
    def __init__(self, changes: Any) -> None:
        self.followed: list[Any] = []

    def follow(self, folder: Any) -> None:
        self.followed.append(folder)


class Running:
    """The copy of the app already running on `port`, if any."""

    def __init__(self, port: int | None = None) -> None:
        self.port = port
        self.focused: list[tuple[int, str]] = []

    def on(self, host: str, port: int) -> bool:
        return port == self.port

    def focus(self, port: int, url: str) -> None:
        self.focused.append((port, url))


class Window:
    """AppWindow: a window that opens (and is closed) or not; the browser opened after a while."""

    def __init__(self, opens: bool = False) -> None:
        self.opens = opens
        self.url, self.server = '', None
        self.later: list[float] = []
        self.threads = SimpleNamespace(after=lambda s, work: self.later.append(s))

    def open(self, url: str) -> bool:
        return self.opens

    def open_browser(self) -> None:
        pass

    def start(self) -> None:  # (as the thread that draws the map icons)
        pass


class Service:
    """The phone view's listener or the update check: started with the state, or not."""

    def __init__(self) -> None:
        self.port = 0
        self.started: list[Any] = []

    def start(self, state: Any) -> None:
        self.started.append(state)


def shown(ready: bool = True, build: bool = False, icons: bool = False, lan: bool = False) -> Any:
    """The app's state as start-up sees it: set up or not, its map to rebuild or icons to draw."""
    state = SimpleNamespace(cfg={'lan': lan}, install={'path': '/games/botw'}, upgrades=0)
    state.game = SimpleNamespace(name='BOTW')
    state.ready = lambda: ready
    state.view = SimpleNamespace(needs_game_build=lambda: build, needs_icons=lambda: icons, build_icons=print)
    state.builder = 'apart'  # what the State builds with
    state.start_upgrade = lambda: setattr(state, 'upgrades', state.upgrades + 1)
    return state
