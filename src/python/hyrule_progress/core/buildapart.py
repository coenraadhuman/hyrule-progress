"""A game's build (setup, a rebuild, a language switch) in a process of its own that ends with it. Reading the game
files takes gigabytes, which Python does not give back to the system once it has them: built in the app's own process,
the app that serves the map beside the game (on a Steam Deck, say) would keep them all. The build's progress, what it
built or how it failed come back over a pipe."""

import multiprocessing
import traceback
from contextlib import suppress
from dataclasses import replace
from multiprocessing import resource_tracker
from typing import Any, Protocol

from .applog import start_log
from .game import BuildJob, Built, Game
from .paths import FROZEN, LOG

GONE = (BrokenPipeError, EOFError, ConnectionResetError)  # the app at the other end of the pipe has quit


class Sending(Protocol):
    """The child's end of the pipe (a Connection, a PipeConnection on Windows)."""

    def send(self, obj: Any) -> None: ...

    def close(self) -> None: ...


class Receiving(Protocol):
    """The app's end."""

    def recv(self) -> Any: ...


class Apart:
    """A game for setupjob.run whose build runs in a process of its own."""

    def __init__(self, game: Game):
        self.game, self.name, self.data_version = game, game.name, game.data_version

    def build(self, job: BuildJob) -> Built:
        return build_apart(self.game, job)


def build_apart(game: Game, request: BuildJob) -> Built:
    """game.build(request) in a new process (spawned, so it starts empty); its progress goes to request.progress."""
    context = multiprocessing.get_context('spawn')
    here, there = context.Pipe(duplex=False)
    # not a daemon: the build starts worker processes of its own (core/workers.py)
    child = context.Process(target=main, args=(game, replace(request, progress=_unset), there), name=f'build {game.id}')
    child.start()
    there.close()
    try:
        return _answer(here, request)
    except EOFError:
        child.join()
        raise RuntimeError(f'The build stopped without a word (exit code {child.exitcode})') from None
    finally:
        child.join()
        _end_tracker()


def _end_tracker() -> None:
    """multiprocessing starts a resource tracker process for the build and keeps it until the app quits: in the
    packaged app another copy of the app (some 55 MB) beside the game, with nothing left to track once the build has
    ended. Python has no public way to end it (tests/.../test_buildapart.py notices if this one goes); the next build
    starts it again."""
    resource_tracker._resource_tracker._stop()  # ty: ignore[missing-attribute] (internal: not in the type stubs)


def _unset(frac: float, msg: str) -> None:
    """In place of the progress callback while the request travels to the new process (the child sets its own)."""


def _answer(here: Receiving, request: BuildJob) -> Built:
    while True:
        kind, value, *more = here.recv()
        if kind == 'progress':
            request.progress(value, *more)
        elif kind == 'built':
            return value
        else:
            raise value


def main(game: Game, request: BuildJob, there: Sending) -> None:
    """Where the new process starts: the app's log, then the build."""
    start_log(FROZEN, LOG)
    build_here(game, request, there)
    there.close()


def build_here(game: Game, request: BuildJob, there: Sending) -> None:
    """Build, and say how far it is and how it ended; once the app has quit, the build stops at its next word to it."""
    with suppress(*GONE):
        _report(game, request, there.send)


def _report(game: Game, request: BuildJob, send) -> None:
    try:
        built = game.build(replace(request, progress=lambda frac, msg: send(('progress', frac, msg))))
    except GONE:
        raise
    except Exception as e:  # sent back whole for the app to report, then raised here too: the process ends with it
        e.add_note(traceback.format_exc())
        send(('failed', e))
        raise
    send(('built', built))
