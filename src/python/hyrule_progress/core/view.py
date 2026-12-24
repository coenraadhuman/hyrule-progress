"""One game as the app reads it: its install, save folder, what setup built from its game files, its saves and the
player's own markers. The State keeps one per game: the one this PC shows, and any other device (the phone view)
looks at, which may be the other game."""

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import language, setupjob
from .config import game_dir, game_settings
from .game import Assets, Game
from .saves import Saves
from .setupjob import have_assets

log = logging.getLogger(__name__)


class GameView:
    def __init__(self, game: Game, cfg: dict[str, Any], data: Path):
        self.game = game
        self.settings = game_settings(cfg, game.id)
        folder = game_dir(data, game.id)
        self.assets = folder / 'assets'
        self.markers = folder / 'markers.json'
        self.install: dict[str, Any] | None = None
        self.save_dir: Path | None = None
        self.built = Assets()
        self.saves = Saves(game, None, self.built)
        self.live = game.live_position(self.settings)  # where Link is while the game runs, if its PC port says

    def reload(self, save_override: str | None = None) -> None:
        """Re-read the install folder and what setup built; `save_override` reads the saves from another folder."""
        install_dir = self.settings.get('install_dir')
        self.install = self.game.inspect(install_dir) if install_dir else None
        folder = save_override or (self.install or {}).get('save_dir')
        self.save_dir = Path(folder) if folder else None
        self.built = setupjob.read_built(self.assets)
        self.saves = Saves(self.game, self.save_dir, self.built)

    def ready(self) -> bool:
        return bool(self.save_dir) and self.built.map_data is not None and have_assets(self.assets)

    def effective_lang(self) -> str:
        """The language of the game text (place, item and quest names): the one chosen, or the PC port's."""
        return language.effective(self.game, self.settings, self.install)

    def _has_game_files(self) -> bool:
        return bool(self.install and self.install.get('game'))

    def needs_game_build(self) -> bool:
        """True when game files are available but the map or its data is missing or from an older version (e.g.
        after an update). The rebuild skips the map tiles when they're already there."""
        return self._has_game_files() and not setupjob.is_current(self.game, self.assets, self.effective_lang())

    def needs_icons(self) -> bool:
        """Game files available but no icons yet, or icons from an older icon set."""
        return self._has_game_files() and not self.game.icons_current(self.assets)

    def build_icons(self, builder: Callable[[Game], setupjob.Builder]) -> None:
        """Map icons from the game files, by what the app builds with (apart). Its own icons stand in if this fails."""
        try:
            if self.install:
                builder(self.game).build_icons(self.install, self.assets)
        except Exception:  # the app's own icons stand in for the game's
            log.exception('%s icons not built', self.game.name)

    def lang_info(self) -> dict[str, Any]:
        return language.info(self.game, self.settings, self.install, setupjob.built_lang(self.assets))
