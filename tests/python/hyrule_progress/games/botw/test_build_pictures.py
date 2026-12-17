"""Where Breath of the Wild keeps a marker's picture: its Compendium photo, else its inventory icon."""

import io
from pathlib import Path

import pytest
from PIL import Image

from hyrule_progress.games.botw import build_pictures


def jpeg(colour: tuple[int, int, int]) -> bytes:
    out = io.BytesIO()
    Image.new('RGB', (28, 28), colour).save(out, 'JPEG')
    return out.getvalue()


FILES = {
    'UI/PictureBook/Enemy_Giant.jpg': jpeg((10, 200, 10)),
    'UI/PictureBook/Item_Apple.jpg': jpeg((200, 10, 10)),
    'UI/StockItem/Item_Apple.sbitemico': b'header BNTX apple',
    'UI/StockItem/Shield_001.sbitemico': b'header BNTX shield',
}


DLC_FILES = {'UI/StockItem/Arrow_Ice.sbitemico': b'header BNTX ice arrow'}


class Romfs:
    """Made-up extracted game files: a Compendium photo of a Hinox and an apple, an inventory icon of an apple and a
    shield, and in the DLC an icon of an arrow."""

    def glob(self, pattern: str, dlc: bool = False) -> list[str]:
        files = {**FILES, **DLC_FILES} if dlc else FILES
        return sorted(p for p in files if Path(p).match(pattern))

    def read(self, rel: str, dlc: bool = True) -> bytes:
        return {**FILES, **DLC_FILES}[rel] if dlc else FILES[rel]


@pytest.fixture
def source(monkeypatch: pytest.MonkeyPatch) -> build_pictures.pictures.Source:
    monkeypatch.setattr(build_pictures.texture, 'textures', lambda bntx: [('icon', len(bntx))])
    monkeypatch.setattr(build_pictures.icons, 'image', lambda bntx, at: Image.new('RGBA', (at, 4), (0, 0, 255, 255)))
    return build_pictures.source(Romfs())


def test_every_photo_and_icon_is_a_picture(source: build_pictures.pictures.Source):
    assert source.names == {'Enemy_Giant', 'Item_Apple', 'Shield_001', 'Arrow_Ice'}


def test_a_photo_comes_before_an_icon(source: build_pictures.pictures.Source):
    assert source.draw('Item_Apple').size == (28, 28)  # the photo, not the icon


def test_an_item_without_a_photo_has_its_inventory_icon(source: build_pictures.pictures.Source):
    icon = source.draw('Shield_001')

    assert icon.size == (len(b'BNTX shield'), 4)


def test_an_item_of_the_dlc_has_its_icon(source: build_pictures.pictures.Source):
    assert source.draw('Arrow_Ice').size == (len(b'BNTX ice arrow'), 4)
