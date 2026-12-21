"""A made-up app window for core/appwindow.py: pywebview's window, the app's state the mini map's place is kept in,
and the threads quitting and the menu guard run on. No window opens."""

import threading
from collections.abc import Callable
from typing import Any

from hyrule_progress.core.windowplace import MIN_SIZE


class Window:
    """pywebview's window: where it is, and what it was asked."""

    def __init__(self, native: Any = None, broken: bool = False) -> None:
        self.x, self.y, self.width, self.height = 100, 50, 1200, 800
        self.on_top = False
        self.min_size = MIN_SIZE
        self.native = native
        self.broken = broken
        self.asked: list[str] = []

    def restore(self) -> None:
        if self.broken:
            raise RuntimeError('window closed')
        self.asked.append('restore')

    def show(self) -> None:
        self.asked.append('show')

    def maximize(self) -> None:
        self.asked.append('maximize')

    def destroy(self) -> None:
        self.asked.append('destroy')

    def resize(self, width: int, height: int) -> None:
        self.width, self.height = width, height

    def move(self, x: int, y: int) -> None:
        self.x, self.y = x, y


class Shown:
    """The app's state as the window keeps the mini map's place in it."""

    def __init__(self, mini: Any = None) -> None:
        self.settings: dict[str, Any] = {'ui': {'mini': mini} if mini else {}}
        self.lock = threading.Lock()
        self.saved = 0

    def save(self) -> None:
        self.saved += 1


class Threads:
    def __init__(self) -> None:
        self.work: list[tuple[float | None, Callable[[], None]]] = []

    def now(self, work: Callable[[], None]) -> None:
        self.work.append((None, work))

    def after(self, seconds: float, work: Callable[[], None]) -> None:
        self.work.append((seconds, work))
