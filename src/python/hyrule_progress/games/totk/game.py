"""Tears of the Kingdom, on PC with TotK Recomp: the core's Game for it."""

from pathlib import Path
from typing import Any

from ...core.paths import WEB
from ...core.port import DataPart, GameCode, PortedGame, read_meta
from . import gamelang, install, savefile, versions

# Bump when what build_mapdata, build_quests or build_outfits write changes: existing installs then rebuild their
# data (not the tiles). 6: outfits.json (and the armor chests say what they hold), 7: location kinds (place names),
# 8: stables, Tech Labs, Malanya, Goddess Statues and cooking pots, 9: bosses' names, titles and Hinox necklaces,
# 10: chest hints, 11: dragons, 12: set bonuses, 13: armor effects in the game text's words,
# 14: set names from what their pieces' names share, 15: schema stones where the event flows say they're handed out,
# 16: what lights the Depths map (Lightroots' metaball scales, lit spots)
DATA_VERSION = 16


class TotK(PortedGame):
    id = 'totk'
    name = 'Tears of the Kingdom'
    data_version = DATA_VERSION
    code = GameCode(install.LAYOUT, savefile, gamelang)
    romfs_folder = 'romfs'
    web = WEB / 'games' / id  # its part of the page, built from src/web/games/<id>

    def tiles_current(self, assets: Path) -> bool:
        """Drawn by the current tile code, in every detail level the map uses (a level added later, such as the
        closest zoom, is drawn by the background update)."""
        meta = read_meta(assets / 'tiles' / 'meta.json')
        return meta.get('version') == versions.TILES_VERSION and set(versions.LODS) <= set(meta.get('lods') or [])

    def icons_current(self, assets: Path) -> bool:
        return read_meta(assets / 'gameicons' / 'meta.json').get('version') == versions.ICONS_VERSION

    def build_outfits(self, part: DataPart, found: Any) -> None:
        self.builder('build_outfits').build(part.rf, found, part.assets / 'outfits.json', lang=part.lang, log=print)
