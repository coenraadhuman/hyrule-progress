"""Breath of the Wild, on PC with Savage Wind Recomp: the core's Game for it."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from ...core.game import PortStart, Progress
from ...core.paths import WEB
from ...core.port import DataPart, GameCode, PortedGame, read_meta
from . import gamelang, install, savefile
from .livegame import LiveGame
from .livereply import live_port

# Bump when what build_mapdata, build_quests or build_outfits write changes: existing installs then rebuild their
# data (not the tiles).
# 3: outfits.json, 4: outfit pictures, 5: location kinds (place names), 6: Korok puzzle types, 7: DLC shrine and
# variant actor names, 8: region names, Captured Memories, Zora monuments, Tech Labs, Malanya, moving-light loops,
# 9: chest/shrine/Hinox hints, Stables, Goddess Statues, cooking pots, 10: hidden quest goals (quests.json),
# 11: dragons, 12: what unlocks a quest, 13: armor effects in the game text's words,
# 14: set names from what their pieces' names share, 15: amiibo rewards from the amiibo drop tables,
# 16: quest rewards and gifts from the event flows, 17: what only the DLC adds (its shrines and chests),
# 18: the DLC's quests and armor (marked, or left out without the DLC)
DATA_VERSION = 18


def _romfs(info: dict[str, Any]) -> Path:
    return Path(info['path']) / 'extracted'


class BotW(PortedGame):
    id = 'botw'
    name = 'Breath of the Wild'
    data_version = DATA_VERSION
    code = GameCode(install.LAYOUT, savefile, gamelang)
    web = WEB / 'games' / id  # its part of the page, built from src/web/games/<id>
    # Savage Wind (its AppImage: Savage_Wind-<version>.AppImage) opens its control port with SAVAGEWIND_CONTROL=<port>
    port_start = PortStart('Savage Wind', 'savage', 'SAVAGEWIND_CONTROL', 'SAVAGEWIND_DATA_ROOT')

    def live_position(self, settings: dict[str, Any]) -> LiveGame:
        """Savage Wind started with SAVAGEWIND_CONTROL=<port> says where Link is (livegame.py)."""
        return LiveGame(live_port(settings))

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

    def build_map(self, part: DataPart, log: Callable[[str], None]) -> None:
        from . import build_mapdata

        build_mapdata.build(part.rf, part.assets / 'map_data.json', lang=part.lang, log=log)

    def build_quests(self, part: DataPart) -> None:
        from . import build_quests

        build_quests.build(part.rf, part.assets / 'quests.json', lang=part.lang, log=lambda m: None)

    def build_outfits(self, part: DataPart, found: Any) -> None:
        from . import build_outfits

        build_outfits.build(part.rf, part.assets / 'outfits.json', lang=part.lang, log=print)
