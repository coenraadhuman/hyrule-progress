"""What the core needs from a game: one subclass of Game per game, in games/<id>/.

The core (server, window, settings, LAN sharing, updates, the page) never imports a game's own modules: it finds
installs, reads saves and builds the map data only through these methods."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar, Protocol

from .paths import WINDOWS

Progress = Callable[[float, str], None]  # (fraction done 0..1, what is being done) for the setup page


@dataclass(frozen=True)
class BuildJob:
    """Build the map data of one install into `assets`: tiles (unless `keep_tiles`), icons, map data, quests and
    outfits, in `lang` if the game files have text for it."""

    install: dict[str, Any]
    assets: Path
    lang: str
    progress: Progress
    keep_tiles: bool = False


@dataclass(frozen=True)
class Built:
    lang: str  # the language the names and quests were built in
    warnings: list[str] = field(default_factory=list)  # parts left out (the map works without them)


@dataclass(frozen=True)
class Assets:
    """What setup built, as the server read it: the map data, the quest list and the outfit list (None: not built)."""

    map_data: dict | None = None
    quests: dict | None = None
    outfits: dict | None = None


class LivePosition(Protocol):
    """Where Link is while the game runs, asked of its PC port, and teleporting him."""

    port: int

    def status(self) -> dict[str, Any]: ...

    def teleport(self, x: Any, y: Any, z: Any) -> dict[str, Any]: ...


@dataclass(frozen=True)
class PortStart:
    """How ▶ Play starts a game's PC port with Link's position on (core/launcher.py)."""

    name: str  # the port, as the player knows it: 'Savage Wind'
    appimage_word: str | None  # in its AppImage's name, any case (None: its AppImage isn't the game)
    port_var: str  # the environment variable that turns its control port on, set to the port
    data_var: str | None  # the one that points it at a game data folder elsewhere (None: it has none)


class Game(ABC):
    id: ClassVar[str]  # 'botw': config key, data folder name
    name: ClassVar[str]  # 'Breath of the Wild'
    data_version: ClassVar[int]  # bump when what build() writes changes: installs then rebuild their data
    exe_names: ClassVar[tuple[str, str]]  # the PC port's game binary: (Windows, elsewhere)
    save_errors: ClassVar[tuple[type[Exception], ...]]  # a save that can't be read (or is being written)
    languages: ClassVar[dict[str, str]]  # {game language code: name} the game has text in
    default_lang: ClassVar[str]
    locales: ClassVar[dict[str, str]]  # {game language code: BCP 47 locale} for the page's numbers and plurals
    web: ClassVar[Path]  # the game's part of the page (game.js, its icons and words): core/web/games/<id>, built
    port_start: ClassVar[PortStart | None] = None  # how ▶ Play starts its PC port, for a port that can be followed

    @property
    def exe(self) -> str:
        """The game binary on this system."""
        return self.exe_names[0] if WINDOWS else self.exe_names[1]

    @abstractmethod
    def inspect(self, path: str | Path) -> dict[str, Any]:
        """Check a folder the user picked: {'path', 'game', 'save_dir', 'slots', 'ok', 'notes', ...}."""

    @abstractmethod
    def detect_installs(self) -> list[dict[str, Any]]:
        """inspect() of every install found in the usual places, the most useful first."""

    @abstractmethod
    def saves(self, save_dir: Path) -> list[tuple[int, Path]]:
        """(slot number, save file) of every save slot in the save folder."""

    @abstractmethod
    def save_info(self, path: Path) -> dict[str, Any]:
        """What the slot list shows of a save (play time, version), read quickly."""

    @abstractmethod
    def read_progress(self, path: Path, assets: Assets) -> dict[str, Any]:
        """What is done in a save, matched against the built data."""

    @abstractmethod
    def game_language(self, install_path: str | None) -> str:
        """The language the PC port shows the game in."""

    @abstractmethod
    def build(self, job: BuildJob) -> Built:
        """Build the map data from the game files (the setup page shows job.progress)."""

    @abstractmethod
    def tiles_current(self, assets: Path) -> bool:
        """Map tiles drawn by the current tile code (older ones get redrawn)."""

    @abstractmethod
    def icons_current(self, assets: Path) -> bool:
        """Map icons from the current icon set."""

    @abstractmethod
    def build_icons(self, install: dict[str, Any], assets: Path) -> None:
        """Map icons from the game files (a second or so)."""

    def live_position(self, settings: dict[str, Any]) -> LivePosition | None:
        """Link's position from the PC port while the game runs, for a port that reports it (settings: the game's)."""
        return None

    def platform_text(self, text: str) -> str:
        """The page's words are written for Windows: elsewhere they name this system's game binary."""
        return text.replace(self.exe_names[0], self.exe)


def _named(game: Game, info: dict[str, Any]) -> dict[str, Any]:
    return {**info, 'game_id': game.id, 'game_name': game.name}


def detect_all(games: list[Game]) -> list[dict[str, Any]]:
    """Installs of every game, in the order of `games`, each with the game it belongs to."""
    return [_named(game, info) for game in games for info in game.detect_installs()]


def inspect_any(games: list[Game], folder: str) -> dict[str, Any]:
    """The folder checked by the game it belongs to (the first game's notes when it is none of them)."""
    checked = [(game, game.inspect(folder)) for game in games]
    game, info = next(((g, i) for g, i in checked if i['ok']), checked[0])
    return _named(game, info)
