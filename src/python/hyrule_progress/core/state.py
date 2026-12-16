"""The app's state: the game shown, its install and save folder, what setup built from its game files, and the
setup job. Every game's part goes through its Game (core/game.py); the HTTP handler in server.py calls in here."""

import logging
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import language, setupjob
from .changes import Changes
from .config import game_dir, game_settings, load_config, migrate, save_config, set_up
from .game import Assets, BuildJob, Game, detect_all, inspect_any
from .paths import PORTABLE, VERSION
from .saves import Saves
from .setupjob import IDLE_JOB, have_assets

log = logging.getLogger(__name__)


class State:
    def __init__(self, games: dict[str, Game], data: Path, save_override: str | None = None):
        self.games = games
        self.config_file = data / 'config.json'
        self.data = data
        self.lock = threading.Lock()
        kept = load_config(self.config_file)
        self.cfg = migrate(kept)
        if self.cfg is not kept:
            self.save()  # in the new form straight away, not only at the next change
        self.save_override = save_override
        self.job: dict[str, Any] = dict(IDLE_JOB)
        self.live: Any = None  # the live position, for a game whose PC port reports it (set by the server)
        self.changes = Changes()  # tells the open pages (core/api/push.py)
        self.follow_saves: Callable[[Path | None], None] = lambda _folder: None  # (the server's FolderWatch.follow)
        self.install: dict[str, Any] | None = None
        self.save_dir: Path | None = None
        self.built = Assets()
        self.saves: Saves
        self._select(self.cfg.get('game'))
        self.reload()

    # ---- the game shown
    def _select(self, game_id: str | None) -> None:
        self.game = self.games.get(game_id or '') or next(iter(self.games.values()))
        self.settings = game_settings(self.cfg, self.game.id)
        folder = game_dir(self.data, self.game.id)
        self.assets = folder / 'assets'
        self.markers = folder / 'markers.json'

    def show_game(self, game_id: str) -> None:
        if game_id not in self.games:
            raise ValueError('Unknown game.')
        if self.job['running']:
            raise ValueError('The app is busy updating the map. Try again in a moment.')
        with self.lock:
            self.cfg['game'] = game_id
            self.save()
            self._select(game_id)
        self.reload()

    def game_list(self) -> list[dict[str, Any]]:
        return [
            {'id': g.id, 'name': g.name, 'set_up': set_up(self.cfg, g.id), 'shown': g is self.game}
            for g in self.games.values()
        ]

    def save(self) -> None:
        save_config(self.config_file, self.cfg)

    def reload(self) -> None:
        """Re-read the install folder and what setup built."""
        install_dir = self.settings.get('install_dir')
        self.install = self.game.inspect(install_dir) if install_dir else None
        sd = self.save_override or (self.install or {}).get('save_dir')
        self.save_dir = Path(sd) if sd else None
        self.built = setupjob.read_built(self.assets)
        self.saves = Saves(self.game, self.save_dir, self.built)
        self.follow_saves(self.save_dir)
        self.changes.notify()

    def ready(self) -> bool:
        return bool(self.save_dir) and self.built.map_data is not None and have_assets(self.assets)

    def setup_status(self, with_candidates: bool = False) -> dict[str, Any]:
        st = {
            'version': VERSION,
            'data_dir': str(self.data),  # where everything is kept (setup's step 2 says so)
            'portable': PORTABLE,
            'ready': self.ready(),
            'install': self.install,
            'save_override': self.save_override,
            'game': {'id': self.game.id, 'name': self.game.name, 'live': self.game.live},
            'games': self.game_list(),
            'game_exe': self.game.exe,
            'assets': {
                'map': have_assets(self.assets),
                'quests': self.built.quests is not None,
                'outfits': self.built.outfits is not None,
            },
            'job': dict(self.job),
            'lang': self.lang_info(),
        }
        if with_candidates:
            st['candidates'] = self.detect_installs()
        return st

    def detect_installs(self) -> list[dict[str, Any]]:
        """Installs of every game, the shown game's first."""
        return detect_all(self._games_shown_first())

    def _games_shown_first(self) -> list[Game]:
        return [self.game, *(g for g in self.games.values() if g is not self.game)]

    def inspect(self, folder: str) -> dict[str, Any]:
        """The folder checked by the game it belongs to (the shown game's notes when it is none of them)."""
        return inspect_any(self._games_shown_first(), folder)

    # ---- setup
    def start_setup(self, folder: str) -> dict[str, Any]:
        info = self.inspect(folder)
        if not info['ok']:
            raise ValueError(' '.join(info['notes']) or f'Not a {self.game.name} folder.')
        if self.job['running']:
            raise ValueError('Setup is already running.')
        with self.lock:
            self.cfg['game'] = info['game_id']
            game_settings(self.cfg, info['game_id'])['install_dir'] = info['path']
            self.save()
            self._select(info['game_id'])
        self.install = info
        self.job = setupjob.started('Starting…')
        self._start_job(info)
        return info

    def rebuild(self) -> dict[str, Any]:
        """Build the map, its icons, names, quests and outfits again from the game files (⚙ Settings, Rebuild): the
        whole setup job with the folder already set up, tiles included."""
        if not (self.install and self.ready()):
            raise ValueError('Set up the app first.')
        return self.start_setup(self.install['path'])

    def start_upgrade(self, message: str = 'Updating the map from your game files…') -> None:
        if self.install and not self.job['running']:
            self.job = setupjob.started(message, upgrade=True)
            self._start_job(self.install)

    def _start_job(self, info: dict[str, Any]) -> None:
        threading.Thread(target=self._setup_job, args=(info,), daemon=True).start()

    def _setup_job(self, info: dict[str, Any]) -> None:
        job, assets = self.job, self.assets
        report = setupjob.reporter(job)

        def progress(frac: float, msg: str) -> None:
            report(frac, msg)
            self.changes.notify()

        request = BuildJob(info, assets, self.effective_lang(), progress, setupjob.keeps_tiles(job, self.game, assets))
        self.changes.notify()
        setupjob.run(self.game, request, job, self.reload)
        self.changes.notify()  # (done or failed: run marks it after reloading)

    def needs_game_build(self) -> bool:
        """True when game files are available but the map or its data is missing or from an older version (e.g.
        after an update). The rebuild skips the map tiles when they're already there."""
        if not (self.install and self.install.get('game')):
            return False
        return not setupjob.is_current(self.game, self.assets, self.effective_lang())

    def needs_icons(self) -> bool:
        """Game files available but no icons yet, or icons from an older icon set."""
        return bool(self.install and self.install.get('game')) and not self.game.icons_current(self.assets)

    def build_icons(self) -> None:
        """Map icons from the game files. The app's own icons are used when this fails."""
        try:
            if self.install:
                self.game.build_icons(self.install, self.assets)
        except Exception:  # the app's own icons stand in for the game's
            log.exception('%s icons not built', self.game.name)

    # ---- language of the game text (place, item and quest names, quest steps)
    def effective_lang(self) -> str:
        return language.effective(self.game, self.settings, self.install)

    def lang_info(self) -> dict[str, Any]:
        return language.info(self.game, self.settings, self.install, setupjob.built_lang(self.assets))

    def set_lang(self, lang: str) -> dict[str, Any]:
        """'auto' (follow the PC port) or a game language code. Rebuilds the map data and quests if needed."""
        if self.job['running']:
            raise ValueError('The app is busy updating the map. Try again in a moment.')
        with self.lock:
            language.choose(self.game, self.settings, lang)
            self.save()
        if self.ready() and self.needs_game_build():
            self.start_upgrade('Switching the language of names and quests…')
        return self.lang_info()
