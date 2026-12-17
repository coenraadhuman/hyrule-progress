"""Where Tears of the Kingdom keeps a marker's picture (core/pictures.py): its Hyrule Compendium photo in full
(UI/Tex/PictureBook/<actor>_Detail.bntx.zs, 1280 x 720), else its inventory icon (UI/Tex/Icon/<actor>.bntx.zs)."""

from PIL import Image

from ...core import icons, pictures

BOOK, PHOTO = 'UI/Tex/PictureBook/', '_Detail.bntx.zs'
ITEMS, ICON = 'UI/Tex/Icon/', '.bntx.zs'


def _names(rf, folder: str, suffix: str) -> frozenset[str]:
    return frozenset(p.removeprefix(folder).removesuffix(suffix) for p in rf.find(folder, suffix))


def aliases(actor: str) -> tuple[str, ...]:
    """The Coliseum's Lynels (Enemy_Lynel_Boss_<rank>) are Lynels of that rank; the one without a rank, a Junior."""
    return actor, actor.replace('_Boss', ''), actor.replace('_Boss', '_Junior')


class _Pictures:
    def __init__(self, rf):
        self.rf = rf
        self.photos = _names(rf, BOOK, PHOTO)

    def draw(self, name: str) -> Image.Image:
        data = self.rf.read(f'{BOOK}{name}{PHOTO}' if name in self.photos else f'{ITEMS}{name}{ICON}')
        return icons.image(data, data.find(b'BRTI'))


def source(rf) -> pictures.Source:
    """The pictures in the game files (a Romfs)."""
    found = _Pictures(rf)
    return pictures.Source(found.photos | _names(rf, ITEMS, ICON), found.draw, aliases)
