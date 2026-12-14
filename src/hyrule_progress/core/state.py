"""The app's state: the game shown, its install and save folder, what setup built from its game files, and the
setup job. Every game's part goes through its Game (core/game.py); the HTTP handler in server.py calls in here."""

import json
import threading
import time
import traceback
from pathlib import Path
from typing import Any

from .config import game_dir, game_settings, migrate
from .filecache import FileCache
from .game import Assets, BuildJob, Game

RETRIES = 5  # the game may be writing the save: read it again this many times
RETRY_WAIT_S = 0.3
PREFS_MAX = 20000  # bytes of view settings kept per game
# The page's view settings (legend, filters, layer, tab, ...) the server keeps for it.
UI_PREFS = frozenset(
    {
        'off',
        'known',
        'mode',
        'layer',
        'tab',
        'slot',
        'qmode',
        'qtargets',
        'qstarts',
        'qsecrets',
        'qopen',
        'omode',
        'oopen',
        'mystery',
        'updateSkip',
        'live',
        'mineOff',
    }
)
IDLE_JOB = {'running': False, 'progress': 0.0, 'message': '', 'error': None, 'done': False}


def load_config(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except OSError, ValueError:
        return {}


def save_config(path: Path, cfg: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2), encoding='utf-8')


def read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except OSError, ValueError:
        return None


def have_assets(assets: Path) -> bool:
    """Map tiles and map data built from the game files."""
    return (assets / 'tiles' / 'meta.json').is_file() and (assets / 'map_data.json').is_file()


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
        self.cache: dict[int, tuple[tuple[int, int], dict]] = {}
        self.live: Any = None  # the live position, for a game whose PC port reports it (set by the server)
        self.install: dict[str, Any] | None = None
        self.save_dir: Path | None = None
        self.built = Assets()
        self._select(self.cfg.get('game'))
        self.reload()

    # ---- the game shown
    def _select(self, game_id: str | None) -> None:
        self.game = self.games.get(game_id or '') or next(iter(self.games.values()))
        self.settings = game_settings(self.cfg, self.game.id)
        folder = game_dir(self.data, self.game.id)
        self.assets = folder / 'assets'
        self.markers = folder / 'markers.json'
        self.save_infos = FileCache(self.game.save_info)  # slot list: polled every few seconds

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
        kept = self.cfg.get('games') or {}
        return [
            {
                'id': g.id,
                'name': g.name,
                'set_up': bool((kept.get(g.id) or {}).get('install_dir')),
                'shown': g is self.game,
            }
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
        self.built = Assets(
            map_data=read_json(self.assets / 'map_data.json'),
            quests=read_json(self.assets / 'quests.json'),
            outfits=read_json(self.assets / 'outfits.json'),
        )
        with self.lock:
            self.cache.clear()

    def ready(self) -> bool:
        return bool(self.save_dir) and self.built.map_data is not None and have_assets(self.assets)

    def setup_status(self, with_candidates: bool = False) -> dict[str, Any]:
        st = {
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
        found = []
        for game in self._games_shown_first():
            found += [{**info, 'game_id': game.id, 'game_name': game.name} for info in game.detect_installs()]
        return found

    def _games_shown_first(self) -> list[Game]:
        return [self.game, *(g for g in self.games.values() if g is not self.game)]

    def inspect(self, folder: str) -> dict[str, Any]:
        """The folder checked by the game it belongs to (the shown game's notes when it is none of them)."""
        checked = [(game, game.inspect(folder)) for game in self._games_shown_first()]
        game, info = next(((g, i) for g, i in checked if i['ok']), checked[0])
        return {**info, 'game_id': game.id, 'game_name': game.name}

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
        self.job = {**IDLE_JOB, 'running': True, 'message': 'Starting…'}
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
            self.job = {**IDLE_JOB, 'running': True, 'message': message, 'upgrade': True}
            self._start_job(self.install)

    def _start_job(self, info: dict[str, Any]) -> None:
        threading.Thread(target=self._setup_job, args=(info,), daemon=True).start()

    def _setup_job(self, info: dict[str, Any]) -> None:
        job, game, assets = self.job, self.game, self.assets

        def progress(frac: float, msg: str) -> None:
            job['progress'], job['message'] = round(frac, 3), msg

        try:
            if not info.get('game'):
                raise RuntimeError(f'No {game.name} game files in this folder.')
            assets.mkdir(parents=True, exist_ok=True)
            keep_tiles = bool(job.get('upgrade')) and game.tiles_current(assets)
            built = game.build(BuildJob(info, assets, self.effective_lang(), progress, keep_tiles))
            if built.warnings:
                job['warning'] = ' '.join(built.warnings)
            source = {'map': 'game', 'data_version': game.data_version, 'lang': built.lang, 'built': time.time()}
            (assets / 'source.json').write_text(json.dumps(source))  # last: a build cut short is redone
            job['progress'], job['message'] = 1.0, 'Done'
            self.reload()
            job['done'] = True
        except Exception as e:
            traceback.print_exc()
            job['error'] = f'{type(e).__name__}: {e}'
        finally:
            job['running'] = False

    def needs_game_build(self) -> bool:
        """True when game files are available but the map or its data is missing or from an older version (e.g.
        after an update). The rebuild skips the map tiles when they're already there."""
        if not (self.install and self.install.get('game')):
            return False
        source = read_json(self.assets / 'source.json') or {}
        return not (
            have_assets(self.assets)
            and source.get('data_version') == self.game.data_version
            and self.game.tiles_current(self.assets)
            and source.get('lang', self.game.default_lang) == self.effective_lang()
        )

    def needs_icons(self) -> bool:
        """Game files available but no icons yet, or icons from an older icon set."""
        return bool(self.install and self.install.get('game')) and not self.game.icons_current(self.assets)

    def build_icons(self) -> None:
        """Map icons from the game files. The app's own icons are used when this fails."""
        try:
            if self.install:
                self.game.build_icons(self.install, self.assets)
        except Exception:
            traceback.print_exc()

    # ---- language of the game text (place, item and quest names, quest steps)
    def effective_lang(self) -> str:
        """The language picked in Settings, or else the one the PC port shows the game in."""
        chosen = self.settings.get('lang')
        if chosen in self.game.languages:
            return chosen
        return self.game.game_language((self.install or {}).get('path'))

    def lang_info(self) -> dict[str, Any]:
        chosen = self.settings.get('lang')
        return {
            'setting': chosen if chosen in self.game.languages else 'auto',
            'game': self.game.game_language((self.install or {}).get('path')),
            'effective': self.effective_lang(),
            'built': (read_json(self.assets / 'source.json') or {}).get('lang'),
            'options': [[k, v] for k, v in self.game.languages.items()],
        }

    def set_lang(self, lang: str) -> dict[str, Any]:
        """'auto' (follow the PC port) or a game language code. Rebuilds the map data and quests if needed."""
        if lang != 'auto' and lang not in self.game.languages:
            raise ValueError('Unknown language.')
        if self.job['running']:
            raise ValueError('The app is busy updating the map. Try again in a moment.')
        with self.lock:
            if lang == 'auto':
                self.settings.pop('lang', None)
            else:
                self.settings['lang'] = lang
            self.save()
        if self.ready() and self.needs_game_build():
            self.start_upgrade('Switching the language of names and quests…')
        return self.lang_info()

    # ---- the page's view settings
    def set_prefs(self, values: Any) -> dict[str, Any]:
        """View settings of the page (legend, filters, layer, tab, ...), kept per game in config.json so they
        survive restarts and are the same in the app window and the browser."""
        if not isinstance(values, dict):
            raise ValueError('prefs must be an object')
        ui = dict(self.settings.get('ui') or {})
        ui.update({k: v for k, v in values.items() if k in UI_PREFS})
        if len(json.dumps(ui)) > PREFS_MAX:
            raise ValueError('prefs too large')
        with self.lock:
            self.settings['ui'] = ui
            self.save()
        return ui

    def set_ui(self, key: str, value: Any) -> None:
        """A ui pref the server itself keeps (where the mini map window was), next to the page's own."""
        with self.lock:
            self.settings['ui'] = {**(self.settings.get('ui') or {}), key: value}
            self.save()

    # ---- saves
    def slots(self) -> list[dict[str, Any]]:
        out = []
        for slot, f in self.game.saves(self.save_dir) if self.save_dir else []:
            entry: dict[str, Any] = {'slot': slot, 'mtime': f.stat().st_mtime}
            try:
                entry.update(self.save_infos.get(f))
            except (*self.game.save_errors, OSError) as e:
                entry['error'] = str(e)
            out.append(entry)
        return out

    def latest_slot(self) -> int | None:
        ok = [s for s in self.slots() if 'error' not in s]
        return max(ok, key=lambda s: (s['mtime'], s.get('playtime', 0)))['slot'] if ok else None

    def progress(self, slot: int) -> dict[str, Any]:
        f = self._save_file(slot)
        st = f.stat()
        key = (st.st_mtime_ns, st.st_size)
        with self.lock:
            hit = self.cache.get(slot)
            if hit and hit[0] == key:
                return hit[1]
        result = {**self._read_save(slot, f), 'slot': slot, 'mtime': st.st_mtime}
        with self.lock:
            self.cache[slot] = (key, result)
        return result

    def _save_file(self, slot: int) -> Path:
        if not self.save_dir:
            raise ValueError('No save folder set yet.')
        for n, f in self.game.saves(self.save_dir):
            if n == slot:
                return f
        raise ValueError(f'No save in slot {slot}.')

    def _read_save(self, slot: int, f: Path) -> dict[str, Any]:
        last: Exception | None = None
        for _ in range(RETRIES):  # the game may be writing the file: retry on a torn read
            try:
                return self.game.read_progress(f, self.built)
            except (*self.game.save_errors, OSError) as e:
                last = e
                time.sleep(RETRY_WAIT_S)
        raise self.game.save_errors[0](f'could not read slot {slot}: {last}')
