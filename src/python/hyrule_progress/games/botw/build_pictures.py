"""Where Breath of the Wild keeps a marker's picture (core/pictures.py): its Hyrule Compendium photo
(UI/PictureBook/<actor>.jpg, 280 px), else its inventory icon (UI/StockItem/<actor>.sbitemico: BFRES with one RGBA
texture), in the base game or the DLC."""

import io

from PIL import Image

from ...core import icons, pictures, texture

BOOK, PHOTO = 'UI/PictureBook/', '.jpg'
ITEMS, ICON = 'UI/StockItem/', '.sbitemico'


def _names(rf, folder: str, suffix: str) -> frozenset[str]:
    return frozenset(p.removeprefix(folder).removesuffix(suffix) for p in rf.glob(f'{folder}*{suffix}', dlc=True))


class _Pictures:
    def __init__(self, rf):
        self.rf = rf
        self.photos = _names(rf, BOOK, PHOTO)

    def draw(self, name: str) -> Image.Image:
        if name in self.photos:
            return Image.open(io.BytesIO(self.rf.read(f'{BOOK}{name}{PHOTO}'))).convert('RGB')
        data = self.rf.read(f'{ITEMS}{name}{ICON}')
        bntx = data[data.find(b'BNTX') :]
        return icons.image(bntx, texture.textures(bntx)[0][1])


def source(rf) -> pictures.Source:
    """The pictures in the game files (a Romfs)."""
    found = _Pictures(rf)
    return pictures.Source(found.photos | _names(rf, ITEMS, ICON), found.draw)
