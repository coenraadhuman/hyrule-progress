"""Map icons taken from your own BotW files: the game's map UI icons and Hyrule Compendium pictures, written
as PNGs to assets/gameicons/ (plus meta.json listing them). Icons the game has no picture for keep this
project's own SVG (src/web/core/icons/, src/web/games/botw/icons/).

Sources:
- Pack/Bootup.pack -> Layout/Common.sblarc -> timg/__Combined.bntx: map UI icons. `^t` textures are colour
  icons; `^s` ones are one-channel masks that the game colours in its layouts, so they are coloured here.
- UI/PictureBook/<actor>.jpg: compendium pictures.
"""

import functools
import io

from PIL import Image

from ...core import icons, texture
from . import gamefiles
from .paths import ASSETS

VERSION = 1  # bump when the icon set or its drawing changes: the app then rebuilds it

# name: (kind, source, colour)
#   ui    - colour icon from the combined UI textures
#   mask  - mask from the combined UI textures (`^s`: one channel; `^t`: two channels, the shape in the
#           second), filled with colour
#   photo - UI/PictureBook/<source>.jpg, cut to a circle
RECIPES = {
    'korok': ('mask', 'Nt_StampIconLeaf_00^s', (236, 196, 72)),
    'shrine': ('mask', 'Nt_MapDungeonNew_00^t', (245, 170, 60)),
    'tower': ('mask', 'Nt_MapTowerNew_00^t', (120, 215, 255)),
    'hinox': ('photo', 'Enemy_Giant_Junior', None),
    'talus': ('photo', 'Enemy_Golem_Junior', None),
    'molduga': ('photo', 'Enemy_Sandworm', None),
    'lynel': ('photo', 'Enemy_Lynel_Junior', None),
    'treasure_chest': ('mask', 'Nt_StampIconTBox_00^s', (240, 190, 90)),
    'player': ('mask', 'Nt_MapPlayerIconNew_00^s', (255, 214, 64)),
}


class _Pictures:
    """Where BotW keeps the pictures its icons are drawn from; the UI textures are read once, when first needed."""

    def __init__(self, rf):
        self.rf = rf

    @functools.cached_property
    def ui(self):
        boot = self.rf.pack('Pack/Bootup.pack', dlc=False)
        bntx = gamefiles.sarc(boot['Layout/Common.sblarc'])['timg/__Combined.bntx']
        return bntx, dict(texture.textures(bntx))

    def draw(self, kind, src, colour):
        if kind == 'photo':
            picture = self.rf.read(f'UI/PictureBook/{src}.jpg', dlc=False)
            return icons.photo(Image.open(io.BytesIO(picture)).convert('RGBA'))
        bntx, index = self.ui
        img = icons.image(bntx, index[src])
        if src.endswith('^t'):  # two channels (BC5): the shape is in green
            img = icons.white_with_alpha(img.getchannel('G'))
        return icons.glyph_icon(img, kind, colour)


def icon_set(rf):
    """The icons, drawn from the game files (a Romfs)."""
    return icons.IconSet(RECIPES, _Pictures(rf).draw, VERSION)


if __name__ == '__main__':
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--extracted', required=True, help="Savage Wind's extracted folder")
    ap.add_argument('--out', default=str(ASSETS / 'gameicons'))
    a = ap.parse_args()
    icons.save_all(icon_set(gamefiles.Romfs(a.extracted)), a.out)
