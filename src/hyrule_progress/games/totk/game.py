"""Tears of the Kingdom, on PC with TotK Recomp: the core's Game for it."""

import json
from pathlib import Path
from typing import Any

from ...core import icons
from ...core.game import Assets, BuildJob, Progress
from ...core.port import GameCode, PortedGame, optional, read_meta, stage
from . import build_icons, build_mapdata, build_outfits, build_quests, gamefiles, gamelang, install, maptiles, savefile

# Bump when what build_mapdata, build_quests or build_outfits write changes: existing installs then rebuild their
# data (not the tiles). 6: outfits.json (and the armor chests say what they hold), 7: location kinds (place names)
DATA_VERSION = 7


def _romfs(info: dict[str, Any]) -> Path:
    return Path(info['path']) / 'romfs'


class TotK(PortedGame):
    id = 'totk'
    name = 'Tears of the Kingdom'
    data_version = DATA_VERSION
    code = GameCode(install, savefile, gamelang)
    web = Path(__file__).resolve().parent / 'web'

    def read_progress(self, path: Path, assets: Assets) -> dict[str, Any]:
        result = savefile.parse(path, assets.map_data or {})
        if assets.quests:
            result['quests'] = savefile.parse_quests(path, assets.quests['quests'], assets.quests.get('logic'))
        if assets.outfits:
            result['outfits'], result['materials'] = savefile.parse_outfits(path, assets.outfits['sets'])
        return result

    def tiles_current(self, assets: Path) -> bool:
        """Drawn by the current tile code, in every detail level the map uses (a level added later, such as the
        closest zoom, is drawn by the background update)."""
        meta = read_meta(assets / 'tiles' / 'meta.json')
        return meta.get('version') == maptiles.TILES_VERSION and set(maptiles.LODS) <= set(meta.get('lods') or [])

    def icons_current(self, assets: Path) -> bool:
        return read_meta(assets / 'gameicons' / 'meta.json').get('version') == build_icons.VERSION

    def open_romfs(self, install: dict[str, Any]) -> gamefiles.Romfs:
        return gamefiles.Romfs(_romfs(install))

    def draw_tiles(self, rf: Any, out: Path, progress: Progress) -> None:
        maptiles.build_tiles(rf, out, progress=progress)

    def draw_icons(self, rf: Any, out: Path) -> None:
        icons.save_all(build_icons.icon_set(rf), out)

    def build_data(self, job: BuildJob, rf: Any, lang: str) -> list[str]:
        romfs = _romfs(job.install)
        mapdata = stage(job.progress, 0.6, 0.8)
        mapdata(0, 'Finding shrines, Koroks and everything else in your game files…')
        placed: dict[str, list] = {}  # where the shopkeepers stand, for the outfits
        out = job.assets / 'map_data.json'
        build_mapdata.build(romfs, out, lang=lang, log=lambda m: mapdata(0.5, m[:80]), placed=placed)
        job.progress(0.8, 'Reading the quest list from your game files…')
        quests = optional(
            'Quest list', lambda: build_quests.build(romfs, job.assets / 'quests.json', lang=lang, log=lambda m: None)
        )
        job.progress(0.9, 'Finding every outfit and where to get it…')
        outfits = optional('Outfit list', lambda: self._outfits(rf, job, lang, placed))
        return [w for w in (quests, outfits) if w]

    def _outfits(self, rf: Any, job: BuildJob, lang: str, placed: dict[str, list]) -> None:
        map_data = json.loads((job.assets / 'map_data.json').read_text(encoding='utf-8'))
        build_outfits.build(rf, job.assets / 'outfits.json', lang=lang, log=print, placed=placed, map_data=map_data)
