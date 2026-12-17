"""Breath of the Wild, on PC with Savage Wind Recomp: the core's Game for it."""

from pathlib import Path
from typing import Any

from ...core.game import Assets, BuildJob, Progress
from ...core.paths import WEB
from ...core.port import GameCode, PortedGame, optional, read_meta, stage
from . import gamelang, install, savefile

# Bump when what build_mapdata, build_quests or build_outfits write changes: existing installs then rebuild their
# data (not the tiles).
# 3: outfits.json, 4: outfit pictures, 5: location kinds (place names), 6: Korok puzzle types, 7: DLC shrine and
# variant actor names, 8: region names, Captured Memories, Zora monuments, Tech Labs, Malanya, moving-light loops,
# 9: chest/shrine/Hinox hints, Stables, Goddess Statues, cooking pots, 10: hidden quest goals (quests.json),
# 11: dragons, 12: the markers' pictures (assets/pictures)
DATA_VERSION = 12


def _romfs(info: dict[str, Any]) -> Path:
    return Path(info['path']) / 'extracted'


class BotW(PortedGame):
    id = 'botw'
    name = 'Breath of the Wild'
    data_version = DATA_VERSION
    code = GameCode(install, savefile, gamelang)
    web = WEB / 'games' / id  # its part of the page, built from src/web/games/<id>
    live = True

    def read_progress(self, path: Path, assets: Assets) -> dict[str, Any]:
        quests = (assets.quests or {}).get('quests')
        outfits = (assets.outfits or {}).get('sets')
        return savefile.parse(path, assets.map_data, quests, outfits)

    def tiles_current(self, assets: Path) -> bool:
        from . import maptiles

        return read_meta(assets / 'tiles' / 'meta.json').get('version') == maptiles.TILES_VERSION

    def icons_current(self, assets: Path) -> bool:
        from . import build_icons

        return read_meta(assets / 'gameicons' / 'meta.json').get('version') == build_icons.VERSION

    def open_romfs(self, install: dict[str, Any]) -> Any:
        from . import gamefiles

        return gamefiles.Romfs(_romfs(install))

    def draw_tiles(self, rf: Any, out: Path, progress: Progress) -> None:
        from . import maptiles

        maptiles.build_tiles(rf, out, progress=progress)

    def draw_icons(self, rf: Any, out: Path) -> None:
        from ...core import icons
        from . import build_icons

        icons.save_all(build_icons.icon_set(rf), out)

    def draw_pictures(self, rf: Any, assets: Path) -> None:
        from ...core import pictures
        from . import build_pictures

        pictures.save_all(build_pictures.source(rf), assets)

    def build_data(self, job: BuildJob, rf: Any, lang: str) -> list[str]:
        from . import build_mapdata, build_outfits, build_quests

        romfs = _romfs(job.install)
        mapdata = stage(job.progress, 0.6, 0.8)
        mapdata(0, 'Finding shrines, Koroks and everything else in your game files…')
        build_mapdata.build(romfs, job.assets / 'map_data.json', lang=lang, log=lambda m: mapdata(0.5, m[:80]))
        job.progress(0.8, 'Reading the quest list from your game files…')
        objs = build_mapdata.placed_actors(rf, log=lambda m: None)  # for the quests and the outfits
        quests = optional(
            'Quest list',
            lambda: build_quests.build(romfs, job.assets / 'quests.json', lang=lang, log=lambda m: None, objs=objs),
        )
        job.progress(0.9, 'Finding every outfit and where to get it…')
        outfits = optional(
            'Outfit list',
            lambda: build_outfits.build(romfs, job.assets / 'outfits.json', lang=lang, log=print, objs=objs),
        )
        return [w for w in (quests, outfits) if w]
