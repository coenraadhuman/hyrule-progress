"""Granian, the Rust web server, embedded in the app: it serves the Starlette app (core/api) and the built map files
from a thread of its own, so the main thread stays free for the app window (pywebview needs it).

Granian's embedded mode is marked experimental, so pyproject.toml pins its version. Its event loop is the thread's
own: stop() asks that loop to stop the server, because the server's stop flag is an asyncio.Event, which only its
own loop may set. The built files (/assets/<game id>/...) are served by Granian itself, without Python, with their
type from the file name (so .webp tiles are always image/webp, whatever the Windows registry says) and a day's cache.
"""

import asyncio
import threading
from pathlib import Path

from granian.constants import Interfaces
from granian.log import LogLevels
from granian.server.embed import Server

STOP_WAIT_S = 5.0  # how long stop() waits for the open requests to finish
JOIN_POLL_S = 0.5  # wait() wakes this often, so Ctrl+C still reaches the main thread


class EmbeddedServer:
    """One listening address: `app` (ASGI) on host:port, and each folder of `static` ({route: folder}) under its
    route. start() returns once the port is open, or raises OSError when it can't be (in use, say)."""

    def __init__(self, app: object, host: str, port: int, static: dict[str, Path]):
        self.port = port
        self.server = Server(
            app,
            address=host,
            port=port,
            interface=Interfaces.ASGI,
            log_level=LogLevels.warning,
            static_path_route=list(static),
            static_path_mount=list(static.values()),
        )
        self.server.on_startup(self._listening)
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run, name=f'granian-{port}', daemon=True)
        self.opened = threading.Event()
        self.error: RuntimeError | None = None

    def start(self) -> None:
        self.thread.start()
        self.opened.wait()
        if self.error is not None:
            self.thread.join()
            raise OSError(str(self.error)) from self.error

    def stop(self) -> None:
        if not self.running():
            return
        self.loop.call_soon_threadsafe(self.server.stop)
        self.thread.join(STOP_WAIT_S)

    def wait(self) -> None:
        """Until the server stops (quit from the page) or Ctrl+C, which stops it."""
        try:
            while self.running():
                self.thread.join(JOIN_POLL_S)
        except KeyboardInterrupt:
            self.stop()

    def running(self) -> bool:
        return self.thread.is_alive()

    def _listening(self) -> None:
        self.opened.set()

    def _run(self) -> None:
        try:
            self.loop.run_until_complete(self.server.serve())
        except RuntimeError as e:  # Granian's own error when it can't listen: start() raises it as an OSError
            self.error = e
        finally:
            self.loop.close()
            self.opened.set()
