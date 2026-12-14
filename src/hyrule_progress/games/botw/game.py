"""Breath of the Wild, on PC with Savage Wind Recomp: the core's Game for it."""

import json
import struct
import traceback
from pathlib import Path
from typing import Any, ClassVar

from ...core.game import Assets, BuildJob, Built, Game, Progress
from . import gamelang, install, savefile

# Bump when what build_mapdata, build_quests or build_outfits write changes: existing installs then rebuild their
# data (not the tiles).
# 3: outfits.json, 4: outfit pictures, 5: location kinds (place names), 6: Korok puzzle types, 7: DLC shrine and
# variant actor names, 8: region names, Captured Memories, Zora monuments, Tech Labs, Malanya, moving-light loops,
# 9: chest/shrine/Hinox hints, Stables, Goddess Statues, cooking pots, 10: hidden quest goals (quests.json),
# 11: dragons
DATA_VERSION = 11


def _stage(progress: Progress, lo: float, hi: float) -> Progress:
    """The progress of one part of the build, as a share of the whole."""
    return lambda frac, msg: progress(lo + (hi - lo) * frac, msg)


def _meta_version(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding='utf-8')).get('version')
    except OSError, ValueError:
        return None


def _romfs(info: dict[str, Any]) -> Path:
    return Path(info['path']) / 'extracted'


class BotW(Game):
    id = 'botw'
    name = 'Breath of the Wild'
    data_version = DATA_VERSION
    exe_names = install.GAME_EXES
    save_errors = (savefile.SaveError, struct.error)
    languages: ClassVar[dict[str, str]] = gamelang.LANGUAGES
    default_lang = gamelang.DEFAULT
    locales: ClassVar[dict[str, str]] = gamelang.LOCALES
    web = Path(__file__).resolve().parent / 'web'
    live = True

    def inspect(self, path: str | Path) -> dict[str, Any]:
        return install.inspect(path)

    def detect_installs(self) -> list[dict[str, Any]]:
        return install.detect_installs()

    def saves(self, save_dir: Path) -> list[tuple[int, Path]]:
        return install.saves(save_dir)

    def save_info(self, path: Path) -> dict[str, Any]:
        return savefile.save_info(path)

    def read_progress(self, path: Path, assets: Assets) -> dict[str, Any]:
        quests = (assets.quests or {}).get('quests')
        outfits = (assets.outfits or {}).get('sets')
        return savefile.parse(path, assets.map_data, quests, outfits)

    def game_language(self, install_path: str | None) -> str:
        return gamelang.game_language(install_path)

    def tiles_current(self, assets: Path) -> bool:
        from . import maptiles

        return _meta_version(assets / 'tiles' / 'meta.json') == maptiles.TILES_VERSION

    def icons_current(self, assets: Path) -> bool:
        from . import build_icons

        return _meta_version(assets / 'gameicons' / 'meta.json') == build_icons.VERSION

    def build_icons(self, install: dict[str, Any], assets: Path) -> None:
        from . import build_icons, gamefiles

        build_icons.build(gamefiles.Romfs(_romfs(install)), assets / 'gameicons', log=print)

    def build(self, job: BuildJob) -> Built:
        from . import build_mapdata, gamefiles, maptiles

        romfs = _romfs(job.install)
        rf = gamefiles.Romfs(romfs)
        lang = job.lang if job.lang in gamelang.available(rf) else gamelang.DEFAULT
        if not job.keep_tiles:
            job.progress(0, 'Drawing the map from your game files…')
            maptiles.build_tiles(rf, job.assets / 'tiles', progress=_stage(job.progress, 0, 0.6))
        self._icons(rf, job.assets)
        mapdata = _stage(job.progress, 0.6, 0.8)
        mapdata(0, 'Finding shrines, Koroks and everything else in your game files…')
        build_mapdata.build(romfs, job.assets / 'map_data.json', lang=lang, log=lambda m: mapdata(0.5, m[:80]))
        job.progress(0.8, 'Reading the quest list from your game files…')
        objs = build_mapdata.placed_actors(rf, log=lambda m: None)  # for the quests and the outfits
        warnings = [w for w in (self._quests(romfs, job, lang, objs), self._outfits(romfs, job, lang, objs)) if w]
        return Built(lang, warnings)

    def _icons(self, rf: Any, assets: Path) -> None:
        from . import build_icons

        try:
            build_icons.build(rf, assets / 'gameicons', log=print)
        except Exception:  # the app's own icons are used instead
            traceback.print_exc()

    def _quests(self, romfs: Path, job: BuildJob, lang: str, objs: Any) -> str:
        from . import build_quests

        try:
            build_quests.build(romfs, job.assets / 'quests.json', lang=lang, log=lambda m: None, objs=objs)
        except Exception as e:  # the map still works without quests
            traceback.print_exc()
            return f'Quest list not built: {e}'
        return ''

    def _outfits(self, romfs: Path, job: BuildJob, lang: str, objs: Any) -> str:
        from . import build_outfits

        job.progress(0.9, 'Finding every outfit and where to get it…')
        try:
            build_outfits.build(romfs, job.assets / 'outfits.json', lang=lang, log=print, objs=objs)
        except Exception as e:  # the map and quests still work without outfits
            traceback.print_exc()
            return f'Outfit list not built: {e}'
        return ''
