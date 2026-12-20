"""A made-up PC port, for tests of what every port shares: its own code (install layout, save and language
modules), and a build that says what it was asked to do."""

from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

from fake_layout import OneSave

from hyrule_progress.core.game import Progress
from hyrule_progress.core.port import DataPart, GameCode, PortedGame


class SaveError(Exception):
    pass


class Save:
    """A save of the made-up port: says which file it was opened from, and nothing is done."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def info(self) -> dict[str, Any]:
        return {'play_time': 60, 'opened': self.path.name}

    def player(self) -> None:
        return None

    def done(self, map_data: dict[str, Any]) -> dict[str, list[bool]]:
        return {}

    found = done


def module(**names: object) -> ModuleType:
    """A made-up module of a game's own code."""
    made = ModuleType('made_up')
    vars(made).update(names)
    return made


CODE = GameCode(
    install=OneSave(),
    savefile=module(SaveError=SaveError, load=Save),
    gamelang=module(
        LANGUAGES={'USen': 'English (US)'},
        DEFAULT='USen',
        LOCALES={'USen': 'en-US'},
        game_language=lambda install_path: f'lang of {install_path}',
        available=lambda rf: ['EUde', 'USen'],
    ),
)


class Port(PortedGame):
    id = 'port'
    name = 'A made-up port'
    data_version = 1
    code = CODE
    web = Path('web')

    def __init__(self, fail_quests: bool = False) -> None:
        self.done: list[str] = []
        self.fail_quests = fail_quests

    def open_romfs(self, install: dict[str, Any]) -> object:
        return f'romfs of {install["path"]}'

    def draw_tiles(self, rf: Any, out: Path, progress: Progress) -> None:
        self.done.append(f'tiles from {rf} to {out.name}')

    def draw_icons(self, rf: Any, out: Path) -> None:
        self.done.append(f'icons from {rf} to {out.name}')

    def build_map(self, part: DataPart, log: Callable[[str], None]) -> object:
        log(f'Reading every section of the map from {part.rf}, which takes a while, and saying so at length')
        self.done.append(f'map in {part.lang}')
        return 'what the map found'

    def build_quests(self, part: DataPart) -> None:
        self.done.append(f'quests to {part.assets.name}')
        if self.fail_quests:
            raise KeyError('Quest/Main.byml')

    def build_outfits(self, part: DataPart, found: object) -> None:
        self.done.append(f'outfits with {found}')
        raise ValueError('cut short')

    def tiles_current(self, assets: Path) -> bool:
        return True

    def icons_current(self, assets: Path) -> bool:
        return True
