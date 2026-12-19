"""Map icons taken from your own TotK files: the game's map UI icons, item icons and Hyrule Compendium
pictures, written as PNGs to assets/gameicons/ (plus meta.json listing them). Icons the game has no
picture for keep this project's own SVG (src/web/core/icons/, src/web/games/totk/icons/).

Sources:
- UI/LayoutArchive/Common.*.blarc.zs -> timg/__Combined.bntx: map UI icons. `^w` textures are white
  glyphs with alpha; `^s` ones are one-channel masks (BC4) that the game colours in its layouts, so they
  are coloured here.
- UI/Tex/Icon/<actor>.bntx.zs: item icons (256 px, with alpha).
- UI/Tex/PictureBook/<actor>_Icon.bntx.zs: compendium pictures (168 px photos).
"""

import functools

from ...core import icons, texture
from . import gamefiles
from .paths import ASSETS

VERSION = 3  # bump when the icon set or its drawing changes: the app then rebuilds it

# name: (kind, source, colour)
#   ui    - white glyph from the combined UI textures
#   mask  - one-channel mask from the combined UI textures, filled with colour
#   item  - UI/Tex/Icon/<source>
#   photo - UI/Tex/PictureBook/<source>_Icon, cut to a circle
RECIPES = {
    'korok_hidden': ('ui', 'MapIconKorok^w', None),
    'korok_carry': ('ui', 'MapIconKorok_x2^w', None),
    'shrine': ('mask', 'MapIconDungeon_L_FrameIcon^s', (245, 170, 60)),
    'lightroot': ('mask', 'MapIconArrivalPoint_L_FrameIcon^s', (205, 235, 105)),
    'cave': ('ui', 'MapIconCaveM_72x72^w', None),
    'well': ('ui', 'MapIconCaveS_72x72^w', None),
    'chasm': ('ui', 'MapIconCaveL_72x72^w', None),
    'location': ('ui', 'MapIconBuildingVillage_58x58^w', None),
    'bubbul': ('item', 'CaveMasterMedal', None),
    'hinox': ('photo', 'Enemy_Giant_Middle', None),
    'talus': ('photo', 'Enemy_Golem_Middle', None),
    'molduga': ('photo', 'Enemy_Sandworm', None),
    'flux_construct': ('photo', 'Enemy_Zonau_BlockMaster_Middle', None),
    'frox': ('photo', 'Enemy_Mogurudo_Middle', None),
    'gleeok': ('photo', 'Enemy_Drake_Fire', None),
    'sages_will': ('item', 'Obj_SageWill', None),
    'old_map': ('item', 'Obj_TreasureMap_00', None),
    'schema_stone': ('item', 'Obj_AutoBuilderDraft_00', None),
    'yiga_schematic': ('item', 'Obj_AutoBuilderDraftAssassin_00', None),
    'skyview_tower': ('mask', 'MapIconTower_00^s', (120, 215, 255)),
    'great_fairy': ('ui', 'MapIconFairy_72x72^w', None),
    'lynel': ('photo', 'Enemy_Lynel_Middle', None),
    'dragon_tear': ('mask', 'MapIconDragonTears_00^s', (150, 240, 190)),
    'armor_chest': ('ui', 'MapIconShopArmor_58x58^w', None),
    'treasure_chest': ('ui', 'MapIconTreasureBox_72x72^w', None),
    'player': ('mask', 'Nt_MapPlayerIconNew_00^s', (255, 214, 64)),
    'sky': ('mask', 'MapTabIcon_Sky^s', (255, 255, 255)),
    'surface': ('mask', 'MapTabIcon_Ground^s', (255, 255, 255)),
    'depths': ('mask', 'MapTabIcon_Cave^s', (255, 255, 255)),
}


class _Pictures:
    """Where TotK keeps the pictures its icons are drawn from; the UI textures are read once, when first needed."""

    def __init__(self, rf):
        self.rf = rf

    @functools.cached_property
    def ui(self):
        path = self.rf.find('UI/LayoutArchive/Common.', '.blarc.zs')[0]
        bntx = gamefiles.sarc(self.rf.read(path))['timg/__Combined.bntx']
        return bntx, dict(texture.textures(bntx))

    def _texture(self, path):
        data = self.rf.read(path)
        return icons.image(data, data.find(b'BRTI'))

    def draw(self, kind, src, colour):
        if kind == 'item':
            item = icons.fit(self._texture(f'UI/Tex/Icon/{src}.bntx.zs'), icons.SIZE - 8)
            return icons.with_outline(item, width=3, opacity=0.6)
        if kind == 'photo':
            return icons.photo(self._texture(f'UI/Tex/PictureBook/{src}_Icon.bntx.zs'))
        bntx, index = self.ui
        return icons.glyph_icon(icons.image(bntx, index[src]), kind, colour)


def icon_set(rf):
    """The icons, drawn from the game files (a Romfs)."""
    return icons.IconSet(RECIPES, _Pictures(rf).draw, VERSION)


if __name__ == '__main__':
    import argparse

    from .build_quests import DEFAULT_ROMFS

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--romfs', help='TotK Recomp romfs folder (default: TOTK_DIR or <drive>:\\Games\\TotK\\romfs)')
    ap.add_argument('--out', default=str(ASSETS / 'gameicons'))
    a = ap.parse_args()
    romfs = a.romfs or next((p for p in DEFAULT_ROMFS if (p / 'index.json').exists()), None)
    if not romfs:
        ap.error('romfs folder not found; pass --romfs')
    icons.save_all(icon_set(gamefiles.Romfs(romfs)), a.out)
