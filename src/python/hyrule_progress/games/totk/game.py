"""Tears of the Kingdom, on PC with TotK Recomp: the core's Game for it."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from ...core import icons
from ...core.game import Assets, Progress
from ...core.paths import WEB
from ...core.port import DataPart, GameCode, PortedGame, read_meta
from . import (
    build_icons,
    build_mapdata,
    build_outfits,
    build_quests,
    gamefiles,
    gamelang,
    install,
    maptiles,
    questlog,
    savefile,
)

# Bump when what build_mapdata, build_quests or build_outfits write changes: existing installs then rebuild their
# data (not the tiles). 6: outfits.json (and the armor chests say what they hold), 7: location kinds (place names),
# 8: stables, Tech Labs, Malanya, Goddess Statues and cooking pots, 9: bosses' names, titles and Hinox necklaces,
# 10: chest hints, 11: dragons, 12: set bonuses, 13: armor effects in the game text's words,
# 14: set names from what their pieces' names share, 15: schema stones where the event flows say they're handed out
DATA_VERSION = 15


def _romfs(info: dict[str, Any]) -> Path:
    return Path(info['path']) / 'romfs'


class TotK(PortedGame):
    id = 'totk'
    name = 'Tears of the Kingdom'
    data_version = DATA_VERSION
    code = GameCode(install.LAYOUT, savefile, gamelang)
    web = WEB / 'games' / id  # its part of the page, built from src/web/games/<id>

    def read_progress(self, path: Path, assets: Assets) -> dict[str, Any]:
        result = savefile.parse(path, assets.map_data or {})
        if assets.quests:
            result['quests'] = questlog.parse_quests(path, assets.quests['quests'], assets.quests.get('logic'))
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

    def build_map(self, part: DataPart, log: Callable[[str], None]) -> build_mapdata.Found:
        return build_mapdata.build(part.rf, part.assets / 'map_data.json', lang=part.lang, log=log)

    def build_quests(self, part: DataPart) -> None:
        build_quests.build(part.rf, part.assets / 'quests.json', lang=part.lang, log=lambda m: None)

    def build_outfits(self, part: DataPart, found: Any) -> None:
        build_outfits.build(part.rf, found, part.assets / 'outfits.json', lang=part.lang, log=print)
