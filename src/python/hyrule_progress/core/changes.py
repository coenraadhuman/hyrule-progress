"""Telling the open pages that what they show may have changed, so they're sent it (core/api/push.py) without the
server checking on a timer: a save file was written (FolderWatch, by the operating system's file notifications,
through watchfiles), the setup job moved on, the game shown or its folders changed (State)."""

import asyncio
import logging
import threading
from collections.abc import Callable, Generator, Iterable
from contextlib import contextmanager
from pathlib import Path

import watchfiles

log = logging.getLogger(__name__)

STOP_WAIT_S = 2  # watchfiles looks at its stop event every 50 ms
Watcher = Callable[..., Iterable[object]]  # watchfiles.watch: a batch of changes each time files change


class Changes:
    """Wakes each page's WebSocket loop; told from any thread."""

    def __init__(self):
        self.lock = threading.Lock()
        self.waiting: set[tuple[asyncio.AbstractEventLoop, asyncio.Event]] = set()

    def notify(self) -> None:
        with self.lock:
            waiting = list(self.waiting)
        for loop, event in waiting:
            loop.call_soon_threadsafe(event.set)

    @contextmanager
    def subscribe(self) -> Generator[asyncio.Event]:
        """An event set at each change while in the block (clear it before checking what changed)."""
        entry = (asyncio.get_running_loop(), asyncio.Event())
        with self.lock:
            self.waiting.add(entry)
        try:
            yield entry[1]
        finally:
            with self.lock:
                self.waiting.discard(entry)


class FolderWatch:
    """Watches the save folder on a thread of its own: each write in it is a change."""

    def __init__(self, changes: Changes, watcher: Watcher = watchfiles.watch):
        self.changes, self.watcher = changes, watcher
        self.folder: Path | None = None
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None

    def follow(self, folder: Path | None) -> None:
        """Watch this folder from now on (None: none)."""
        if folder == self.folder:
            return
        self.stop()
        self.folder = folder
        if folder is None or not folder.is_dir():
            return
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._run, args=(folder, self.stop_event), daemon=True, name='saves')
        self.thread.start()

    def stop(self) -> None:
        if self.thread:
            self.stop_event.set()
            self.thread.join(STOP_WAIT_S)
            self.thread = None

    def _run(self, folder: Path, stop: threading.Event) -> None:
        try:
            for _ in self.watcher(folder, stop_event=stop):
                self.changes.notify()
        except OSError as e:  # (the folder went away)
            log.warning('Stopped watching %s: %s', folder, e)
