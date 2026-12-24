"""The app's state: the game shown, its install and save folder, what setup built from its game files, and the
setup job. Every game's part goes through its Game (core/game.py); the routes in api/ call in here."""

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import buildapart, language, setupjob
from .changes import Changes
from .config import game_settings, load_config, migrate, save_config, set_up
from .game import BuildJob, Game, detect_all, inspect_any
from .paths import PORTABLE, VERSION
from .saves import Saves
from .view import GameView


class State:
    builder: Callable[[Game], setupjob.Builder] = buildapart.Apart  # built apart, its gigabytes go back with it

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
        self.job: dict[str, Any] = dict(setupjob.IDLE_JOB)
        self.changes = Changes()  # tells the open pages (core/api/push.py)
        self.follow_saves: Callable[[Path | None], None] = lambda _folder: None  # (the server's FolderWatch.follow)
        self.views: dict[str, GameView] = {}
        self._views_lock = threading.Lock()
        self._select(self.cfg.get('game'))
        self.reload()

    # ---- the game shown
    def _select(self, game_id: str | None) -> None:
        self.view = self._view(self.games.get(game_id or '') or next(iter(self.games.values())))

    def _view(self, game: Game) -> GameView:
        """The game's view, made the first time (not read yet: reload() reads it)."""
        with self._views_lock:
            return self.views.setdefault(game.id, GameView(game, self.cfg, self.data))

    def view_for(self, game_id: str | None) -> GameView:
        """The game another device looks at (the phone view picks its own): the one shown for an unknown one."""
        game = self.games.get(game_id or '')
        if game is None or game is self.game:
            return self.view
        new = game.id not in self.views
        view = self._view(game)
        if new:
            view.reload()  # (the save folder setting is for the game this PC shows)
        return view

    # the game shown's parts, as the routes ask for them
    @property
    def game(self) -> Game:
        return self.view.game

    @property
    def settings(self) -> dict[str, Any]:
        return self.view.settings

    @property
    def saves(self) -> Saves:
        return self.view.saves

    @property
    def install(self) -> dict[str, Any] | None:
        return self.view.install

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
        self.start_upgrade()

    def game_list(self, shown: Game | None = None) -> list[dict[str, Any]]:
        """Every game, whether it is set up and whether it is `shown` (by default the one this PC shows)."""
        shown = shown or self.game
        return [
            {'id': g.id, 'name': g.name, 'set_up': set_up(self.cfg, g.id), 'shown': g is shown}
            for g in self.games.values()
        ]

    def save(self) -> None:
        save_config(self.config_file, self.cfg)

    def reload(self) -> None:
        """Re-read the install folder and what setup built."""
        self.view.reload(self.save_override)
        self.follow_saves(self.view.save_dir)
        self.changes.notify()

    def ready(self) -> bool:
        return self.view.ready()

    def setup_status(self, with_candidates: bool = False) -> dict[str, Any]:
        st = {
            'version': VERSION,
            'data_dir': str(self.data),  # where everything is kept (setup's step 2 says so)
            'portable': PORTABLE,
            'ready': self.ready(),
            'install': self.install,
            'save_override': self.save_override,
            'game': {'id': self.game.id, 'name': self.game.name, 'live': self.view.live is not None},
            'games': self.game_list(),
            'game_exe': self.game.exe,
            'assets': {
                'map': setupjob.have_assets(self.view.assets),
                'quests': self.view.built.quests is not None,
                'outfits': self.view.built.outfits is not None,
            },
            'job': dict(self.job),
            'lang': self.view.lang_info(),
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
        self.view.install = info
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
        """Build the shown game's data again when it is missing, from an older version or in another language."""
        if self.install and not self.job['running'] and self.ready() and self.view.needs_game_build():
            self.job = setupjob.started(message, upgrade=True)
            self._start_job(self.install)

    def _start_job(self, info: dict[str, Any]) -> None:
        threading.Thread(target=self._setup_job, args=(info,), daemon=True).start()

    def _setup_job(self, info: dict[str, Any]) -> None:
        job, assets = self.job, self.view.assets
        report = setupjob.reporter(job)

        def progress(frac: float, msg: str) -> None:
            report(frac, msg)
            self.changes.notify()

        request = BuildJob(info, assets, self.effective_lang(), progress, setupjob.keeps_tiles(job, self.game, assets))
        self.changes.notify()
        setupjob.run(self.builder(self.game), request, job, self.reload)
        self.changes.notify()  # (done or failed: run marks it after reloading)

    # ---- language of the game text (place, item and quest names, quest steps)
    def effective_lang(self) -> str:
        return self.view.effective_lang()

    def set_lang(self, lang: str) -> dict[str, Any]:
        """'auto' (follow the PC port) or a game language code. Rebuilds the map data and quests if needed."""
        if self.job['running']:
            raise ValueError('The app is busy updating the map. Try again in a moment.')
        with self.lock:
            language.choose(self.game, self.settings, lang)
            self.save()
        self.start_upgrade('Switching the language of names and quests…')
        return self.view.lang_info()
