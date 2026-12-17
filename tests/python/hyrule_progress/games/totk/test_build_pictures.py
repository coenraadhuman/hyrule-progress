"""Where Tears of the Kingdom keeps a marker's picture: its Compendium photo in full, else its inventory icon; the
Coliseum's Lynels have the picture of their rank."""

import pytest
from PIL import Image

from hyrule_progress.core import pictures
from hyrule_progress.games.totk import build_pictures

FILES = {
    'UI/Tex/PictureBook/Enemy_Lynel_Junior_Detail.bntx.zs': b'BRTI junior',
    'UI/Tex/PictureBook/Enemy_Lynel_Junior_Icon.bntx.zs': b'BRTI small junior',
    'UI/Tex/PictureBook/Enemy_Lynel_Middle_Detail.bntx.zs': b'BRTI middle',
    'UI/Tex/PictureBook/Item_Apple_Detail.bntx.zs': b'BRTI photo of an apple',
    'UI/Tex/Icon/Item_Apple.bntx.zs': b'BRTI apple',
    'UI/Tex/Icon/Weapon_Bow_001.bntx.zs': b'BRTI bow',
}


class Romfs:
    """Made-up game files: full Compendium photos of two Lynels and an apple, inventory icons of an apple and a bow."""

    def find(self, prefix: str, suffix: str = '') -> list[str]:
        return sorted(p for p in FILES if p.startswith(prefix) and p.endswith(suffix))

    def read(self, path: str) -> bytes:
        return FILES[path]


@pytest.fixture
def source(monkeypatch: pytest.MonkeyPatch) -> pictures.Source:
    """Each picture as wide as its file is long, so a test can tell which file it came from."""
    monkeypatch.setattr(build_pictures.icons, 'image', lambda data, at: Image.new('RGBA', (len(data[at:]), 2)))
    return build_pictures.source(Romfs())


def test_every_full_photo_and_icon_is_a_picture(source: pictures.Source):
    assert source.names == {'Enemy_Lynel_Junior', 'Enemy_Lynel_Middle', 'Item_Apple', 'Weapon_Bow_001'}


def test_a_full_photo_comes_before_an_icon(source: pictures.Source):
    assert source.draw('Item_Apple').width == len(b'BRTI photo of an apple')
    assert source.draw('Weapon_Bow_001').width == len(b'BRTI bow')


@pytest.mark.parametrize(
    ('actor', 'picture'),
    [('Enemy_Lynel_Boss_Middle', 'Enemy_Lynel_Middle'), ('Enemy_Lynel_Boss', 'Enemy_Lynel_Junior')],
)
def test_a_coliseum_lynel_has_the_picture_of_its_rank(source: pictures.Source, actor: str, picture: str):
    assert pictures.resolve(actor, source.names, source.aliases) == picture
