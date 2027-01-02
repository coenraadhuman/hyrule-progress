"""What the two PC ports share of being a Game: their own install, save and language modules, and a build that
draws the map tiles, then the icons, then reads the map data, quests and outfits, in the language asked for."""

import importlib
import json
import logging
import struct
from abc import abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, ClassVar

from .game import Assets, BuildJob, Built, Game, Progress
from .installs import InstallLayout
from .livegame import LiveGame
from .livereply import Dialect, control
from .progress import read as read_save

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
MAP_DONE, QUESTS_DONE = 0.8, 0.9  # where the map data and the quests end on it
LOG_ROOM = 80  # characters of a build message the setup page has room for


def draw_base(job: BuildJob, tiles: Callable[[Progress], object], icons: Callable[[], object]) -> None:
    """The first part of a build: the map tiles (unless kept), then the icons (the app's own if these fail)."""
    if not job.keep_tiles:
        job.progress(0, 'Drawing the map from your game files…')
        tiles(stage(job.progress, 0, TILES_SHARE))
    optional('Icons', icons)


@dataclass(frozen=True)
class DataPart:
    """What each part of the data build reads and writes: the game files, the language of their text, and the
    folder the app reads its data from."""

    rf: Any
    lang: str
    assets: Path


@dataclass(frozen=True)
class GameCode:
    """A PC port's own parts: its install layout, and its savefile (SaveError, load: a save as a progress.Save) and
    gamelang (LANGUAGES, DEFAULT, LOCALES, game_language, available) modules."""

    install: InstallLayout
    savefile: ModuleType
    gamelang: ModuleType


class PortedGame(Game):
    """A game whose installs, saves and languages are found by modules of its own (games/<id>/install.py, ...), and
    whose build is too: gamefiles, maptiles, build_icons, build_mapdata, build_quests and build_outfits."""

    code: ClassVar[GameCode]
    romfs_folder: ClassVar[str]  # the install's folder of game files
    speaks: ClassVar[Dialect | None]

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        code = cls.code
        cls.exe_names, cls.port_start, cls.speaks = code.install.exes, code.install.start, code.install.speaks
        cls.save_errors = (code.savefile.SaveError, struct.error)  # struct.error: a save cut short
        cls.languages, cls.default_lang = code.gamelang.LANGUAGES, code.gamelang.DEFAULT
        cls.locales = code.gamelang.LOCALES

    def live_position(self, settings: dict[str, Any]) -> LiveGame | None:
        """Link's position from the port's control socket (core/livegame.py), on the port the settings name."""
        return LiveGame(control(self.speaks, settings)) if self.speaks else None

    def inspect(self, path: str | Path) -> dict[str, Any]:
        return self.code.install.inspect(path)

    def detect_installs(self) -> list[dict[str, Any]]:
        return self.code.install.detect_installs()

    def saves(self, save_dir: Path) -> list[tuple[int, Path]]:
        return self.code.install.saves(save_dir)

    def save_info(self, path: Path) -> dict[str, Any]:
        return self.code.savefile.load(path).info()

    def read_progress(self, path: Path, assets: Assets) -> dict[str, Any]:
        return read_save(self.code.savefile.load(path), assets)

    def game_language(self, install_path: str | None) -> str:
        return self.code.gamelang.game_language(install_path)

    def build_language(self, job: BuildJob, available: list[str]) -> str:
        """The language asked for, if the game files have text in it; else the default."""
        return job.lang if job.lang in available else self.default_lang

    def builder(self, name: str) -> ModuleType:
        """One of the game's build modules (games/<id>/<name>.py), imported when a build first asks for it: only the
        build's own process (core/buildapart.py) loads them and the libraries they read the game files with."""
        return importlib.import_module(f'{type(self).__module__.rpartition(".")[0]}.{name}')

    def open_romfs(self, install: dict[str, Any]) -> Any:
        """The game files of an install, to read from."""
        return self.builder('gamefiles').Romfs(Path(install['path']) / self.romfs_folder)

    def draw_tiles(self, rf: Any, out: Path, progress: Progress) -> None:
        """The map tiles, into `out`."""
        self.builder('maptiles').build_tiles(rf, out, progress=progress)

    def draw_icons(self, rf: Any, out: Path) -> None:
        """The map icons, into `out`."""
        from . import icons

        icons.save_all(self.builder('build_icons').icon_set(rf), out)

    def build_map(self, part: DataPart, log: Callable[[str], None]) -> Any:
        """map_data.json: what it found, for the outfits."""
        return self.builder('build_mapdata').build(part.rf, part.assets / 'map_data.json', lang=part.lang, log=log)

    def build_quests(self, part: DataPart) -> None:
        """quests.json."""
        self.builder('build_quests').build(part.rf, part.assets / 'quests.json', lang=part.lang, log=lambda m: None)

    @abstractmethod
    def build_outfits(self, part: DataPart, found: Any) -> None:
        """outfits.json, from the game files and what the map data build `found`."""

    def build_data(self, job: BuildJob, rf: Any, lang: str) -> list[str]:
        """The map data, then the quests and the outfits, which the map works without (the build's progress from
        60 %): warnings for the parts left out."""
        part = DataPart(rf, lang, job.assets)
        mapdata = stage(job.progress, TILES_SHARE, MAP_DONE)
        mapdata(0, 'Finding shrines, Koroks and everything else in your game files…')
        found = self.build_map(part, lambda m: mapdata(0.5, m[:LOG_ROOM]))
        job.progress(MAP_DONE, 'Reading the quest list from your game files…')
        quests = optional('Quest list', lambda: self.build_quests(part))
        job.progress(QUESTS_DONE, 'Finding every outfit and where to get it…')
        outfits = optional('Outfit list', lambda: self.build_outfits(part, found))
        return [w for w in (quests, outfits) if w]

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
        return Built(lang, self.build_data(job, rf, lang))
