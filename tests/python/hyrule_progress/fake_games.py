"""Made-up games for the State tests: each keeps its saves as small JSON files in tmp_path."""

import json
import os
from pathlib import Path
from typing import Any, ClassVar

from hyrule_progress.core.game import Assets, BuildJob, Built, Game
from hyrule_progress.core.state import State


class BadSave(Exception):
    pass


class FakeGame(Game):
    """A game whose install is any folder with a `<id>.marker` file, and saves `<slot>.sav` holding JSON."""

    data_version = 3
    exe_names = ('fake.exe', 'fake')
    save_errors = (BadSave,)
    languages: ClassVar[dict[str, str]] = {'USen': 'English (US)', 'EUde': 'Deutsch'}
    default_lang = 'USen'
    locales: ClassVar[dict[str, str]] = {'USen': 'en-US', 'EUde': 'de-DE'}
    web = Path('/nowhere')
    warnings: ClassVar[list[str]] = ['no outfits']

    def __init__(self):
        self.built: list[BuildJob] = []

    def inspect(self, path: str | Path) -> dict[str, Any]:
        p = Path(path)
        ok = (p / f'{self.id}.marker').is_file()
        saves = p / 'saves'
        return {
            'path': str(p),
            'game': ok,
            'save_dir': str(saves) if ok else None,
            'slots': len(self.saves(saves)) if ok else 0,
            'ok': ok,
            'notes': [] if ok else [f'not a {self.name} folder'],
        }

    def detect_installs(self) -> list[dict[str, Any]]:
        return []

    def saves(self, save_dir: Path) -> list[tuple[int, Path]]:
        return sorted((int(f.stem), f) for f in save_dir.glob('*.sav'))

    def save_info(self, path: Path) -> dict[str, Any]:
        try:
            return {'playtime': json.loads(path.read_text())['playtime']}
        except ValueError as e:
            raise BadSave(str(e)) from e

    def read_progress(self, path: Path, assets: Assets) -> dict[str, Any]:
        save = json.loads(path.read_text())
        if 'broken' in save:
            raise BadSave('torn')
        return {'found': save['found'], 'of': len((assets.map_data or {}).get('things', []))}

    def game_language(self, install_path: str | None) -> str:
        return 'EUde'

    def build(self, job: BuildJob) -> Built:
        self.built.append(job)
        job.progress(0.5, 'drawing')
        (job.assets / 'tiles').mkdir(parents=True, exist_ok=True)
        (job.assets / 'tiles' / 'meta.json').write_text('{}')
        (job.assets / 'map_data.json').write_text(json.dumps({'things': [1, 2, 3]}))
        return Built(lang=job.lang, warnings=self.warnings)

    def tiles_current(self, assets: Path) -> bool:
        return (assets / 'tiles' / 'meta.json').is_file()

    def icons_current(self, assets: Path) -> bool:
        return True

    def build_icons(self, install: dict[str, Any], assets: Path) -> None:
        pass


class FakeBotW(FakeGame):
    id = 'botw'
    name = 'BOTW'


class FakeTotK(FakeGame):
    id = 'totk'
    name = 'TOTK'


class SyncState(State):
    """Runs the setup job straight away instead of in a thread, and builds in this process."""

    def _start_job(self, info: dict[str, Any]) -> None:
        self._setup_job(info)

    builder = staticmethod(lambda game: game)


def install(tmp_path: Path, game_id: str, slots: dict[int, dict] | None = None) -> Path:
    folder = tmp_path / f'{game_id}-install'
    (folder / 'saves').mkdir(parents=True)
    (folder / f'{game_id}.marker').write_text('')
    for slot, save in (slots or {}).items():
        (folder / 'saves' / f'{slot}.sav').write_text(json.dumps(save))
    return folder


def config(data: Path) -> dict:
    return json.loads((data / 'config.json').read_text())


class FoundGame(FakeTotK):
    """A TotK that finds one install by itself, and builds everything."""

    warnings: ClassVar[list[str]] = []

    def detect_installs(self) -> list[dict[str, Any]]:
        return [{'path': '/games/totk', 'ok': True}]


class BrokenGame(FakeBotW):
    """A BotW whose build and icons fail."""

    def build(self, job: BuildJob) -> Built:
        raise RuntimeError('no map in these files')

    def icons_current(self, assets: Path) -> bool:
        return False

    def build_icons(self, install: dict[str, Any], assets: Path) -> None:
        raise OSError('no icons')


class PidGame(FakeBotW):
    """A BotW whose build and icons note which process they ran in, beside what they built."""

    def build(self, job: BuildJob) -> Built:
        job.assets.mkdir(parents=True, exist_ok=True)
        (job.assets / 'pid').write_text(str(os.getpid()))
        return super().build(job)

    def build_icons(self, install: dict[str, Any], assets: Path) -> None:
        assets.mkdir(parents=True, exist_ok=True)
        (assets / 'icons-pid').write_text(str(os.getpid()))


class DyingGame(FakeBotW):
    """A BotW whose build ends its process without a word, as a crash would."""

    def build(self, job: BuildJob) -> Built:
        os._exit(3)


class BusyState(SyncState):
    def _start_job(self, info: dict[str, Any]) -> None:
        pass  # stays running
