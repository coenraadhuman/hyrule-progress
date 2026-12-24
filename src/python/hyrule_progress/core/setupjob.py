"""The setup job: build a game's data from its game files into its assets folder, reporting progress in a job dict
the setup page is sent, and tell when that build is out of date."""

import json
import logging
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from . import jsonfile
from .game import Assets, BuildJob, Built, Game, Progress

log = logging.getLogger(__name__)

IDLE_JOB = {'running': False, 'progress': 0.0, 'message': '', 'error': None, 'done': False}
SOURCE = 'source.json'  # what was built, from which data version and in which language; written last


class Builder(Protocol):
    """What a run builds with: a Game, or one whose build runs apart (core/buildapart.py)."""

    @property
    def name(self) -> str: ...

    @property
    def data_version(self) -> int: ...

    def build(self, job: BuildJob) -> Built: ...

    def build_icons(self, install: dict[str, Any], assets: Path) -> None: ...


def started(message: str, **extra: Any) -> dict[str, Any]:
    """A job that has just begun; `upgrade=True` marks one the app started itself, after an update."""
    return {**IDLE_JOB, 'running': True, 'message': message, **extra}


def reporter(job: dict[str, Any]) -> Progress:
    def progress(frac: float, msg: str) -> None:
        job['progress'], job['message'] = round(frac, 3), msg

    return progress


def have_assets(assets: Path) -> bool:
    """Map tiles and map data built from the game files."""
    return (assets / 'tiles' / 'meta.json').is_file() and (assets / 'map_data.json').is_file()


def keeps_tiles(job: dict[str, Any], game: Game, assets: Path) -> bool:
    """An upgrade (new data version or language) redraws the tiles only when the tile code changed."""
    return bool(job.get('upgrade')) and game.tiles_current(assets)


def read_built(assets: Path) -> Assets:
    """The map data, quests and outfits setup built (None for each one it could not build)."""
    return Assets(*(jsonfile.read(assets / name) for name in ('map_data.json', 'quests.json', 'outfits.json')))


def built_lang(assets: Path) -> str | None:
    return (jsonfile.read(assets / SOURCE) or {}).get('lang')


def is_current(game: Game, assets: Path, lang: str) -> bool:
    """Built by this version of the game's code, with current tiles, in `lang`."""
    source = jsonfile.read(assets / SOURCE) or {}
    return (
        have_assets(assets)
        and source.get('data_version') == game.data_version
        and game.tiles_current(assets)
        and source.get('lang', game.default_lang) == lang
    )


def run(game: Builder, request: BuildJob, job: dict[str, Any], then: Callable[[], None]) -> None:
    """Build, record it, call `then` (the app re-reads what was built) and mark the job done; or report the error."""
    try:
        _build(game, request, job)
        then()
        job['done'] = True
    except Exception as e:  # any failure ends the build: the setup page shows it, app.log has the traceback
        log.exception('Setting up %s failed', game.name)
        job['error'] = f'{type(e).__name__}: {e}'
    finally:
        job['running'] = False


def _build(game: Builder, request: BuildJob, job: dict[str, Any]) -> None:
    if not request.install.get('game'):
        raise RuntimeError(f'No {game.name} game files in this folder.')
    request.assets.mkdir(parents=True, exist_ok=True)
    built = game.build(request)
    if built.warnings:
        job['warning'] = ' '.join(built.warnings)
    source = {'map': 'game', 'data_version': game.data_version, 'lang': built.lang, 'built': time.time()}
    (request.assets / SOURCE).write_text(json.dumps(source))  # last: a build cut short is redone
    job['progress'], job['message'] = 1.0, 'Done'
