"""What the two PC ports share of being a Game: their own install, save and language modules, and a build that
draws the map tiles, then the icons, then reads the map data, quests and outfits, in the language asked for, and
last takes the markers' pictures."""

import json
import logging
import struct
from abc import abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, ClassVar

from .game import BuildJob, Built, Game, Progress

log = logging.getLogger(__name__)


def stage(progress: Progress, lo: float, hi: float) -> Progress:
    """The progress of one part of the build, as a share of the whole."""
    return lambda frac, msg: progress(lo + (hi - lo) * frac, msg)


def read_meta(path: Path) -> dict[str, Any]:
    """A meta.json the build wrote (tiles, icons): {} when it's missing or broken."""
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except OSError, ValueError:
        return {}


def optional(part: str, build: Callable[[], object]) -> str:
    """Build a part the map works without. Whatever stops it (the game files differ from the ones this was written
    for, or are cut short) is logged with its traceback and becomes a warning the setup page shows."""
    try:
        build()
    except Exception as e:
        log.exception('%s not built', part)
        return f'{part} not built: {e}'
    return ''


TILES_SHARE = 0.6  # of the build's progress bar: drawing the tiles is most of the work
PICTURES_AT = 0.95  # the pictures come last, after the map data, quests and outfits


def draw_base(job: BuildJob, tiles: Callable[[Progress], object], icons: Callable[[], object]) -> None:
    """The first part of a build: the map tiles (unless kept), then the icons (the app's own if these fail)."""
    if not job.keep_tiles:
        job.progress(0, 'Drawing the map from your game files…')
        tiles(stage(job.progress, 0, TILES_SHARE))
    optional('Icons', icons)


@dataclass(frozen=True)
class GameCode:
    """A PC port's own modules: install (GAME_EXES, inspect, detect_installs, saves), savefile (SaveError,
    save_info) and gamelang (LANGUAGES, DEFAULT, LOCALES, game_language, available)."""

    install: ModuleType
    savefile: ModuleType
    gamelang: ModuleType


class PortedGame(Game):
    """A game whose installs, saves and languages are found by modules of its own (games/<id>/install.py, ...)."""

    code: ClassVar[GameCode]

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        code = cls.code
        cls.exe_names = code.install.GAME_EXES
        cls.save_errors = (code.savefile.SaveError, struct.error)  # struct.error: a save cut short
        cls.languages, cls.default_lang = code.gamelang.LANGUAGES, code.gamelang.DEFAULT
        cls.locales = code.gamelang.LOCALES

    def inspect(self, path: str | Path) -> dict[str, Any]:
        return self.code.install.inspect(path)

    def detect_installs(self) -> list[dict[str, Any]]:
        return self.code.install.detect_installs()

    def saves(self, save_dir: Path) -> list[tuple[int, Path]]:
        return self.code.install.saves(save_dir)

    def save_info(self, path: Path) -> dict[str, Any]:
        return self.code.savefile.save_info(path)

    def game_language(self, install_path: str | None) -> str:
        return self.code.gamelang.game_language(install_path)

    def build_language(self, job: BuildJob, available: list[str]) -> str:
        """The language asked for, if the game files have text in it; else the default."""
        return job.lang if job.lang in available else self.default_lang

    @abstractmethod
    def open_romfs(self, install: dict[str, Any]) -> Any:
        """The game files of an install, to read from."""

    @abstractmethod
    def draw_tiles(self, rf: Any, out: Path, progress: Progress) -> None:
        """The map tiles, into `out`."""

    @abstractmethod
    def draw_icons(self, rf: Any, out: Path) -> None:
        """The map icons, into `out`."""

    @abstractmethod
    def build_data(self, job: BuildJob, rf: Any, lang: str) -> list[str]:
        """The map data, quests and outfits (the build's progress from 60 %): warnings for the parts left out."""

    @abstractmethod
    def draw_pictures(self, rf: Any, assets: Path) -> None:
        """The pictures of the markers in the map data, into assets/pictures (core/pictures.py)."""

    def build_icons(self, install: dict[str, Any], assets: Path) -> None:
        self.draw_icons(self.open_romfs(install), assets / 'gameicons')

    def build(self, job: BuildJob) -> Built:
        rf = self.open_romfs(job.install)
        lang = self.build_language(job, self.code.gamelang.available(rf))
        draw_base(
            job,
            tiles=lambda progress: self.draw_tiles(rf, job.assets / 'tiles', progress),
            icons=lambda: self.draw_icons(rf, job.assets / 'gameicons'),
        )
        warnings = self.build_data(job, rf, lang)
        job.progress(PICTURES_AT, 'Taking the pictures of bosses and treasures from your game files…')
        pictures = optional('Pictures', lambda: self.draw_pictures(rf, job.assets))
        return Built(lang, [*warnings, pictures] if pictures else warnings)
