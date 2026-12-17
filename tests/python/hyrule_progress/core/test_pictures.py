"""The pictures a marker's card shows: the one its kind or its chest's contents has in the game files (a variant
falling back to its base kind's), drawn once each into the assets' pictures folder with a list of who uses which."""

import json
from pathlib import Path

from PIL import Image

from hyrule_progress.core import pictures
from hyrule_progress.core.pictures import Source

MAP_DATA = {
    'hinoxes': [{'actor': 'Enemy_Ogre_Blue'}, {'actor': 'Enemy_Ogre_Blue_AllDay'}, {'actor': 'Enemy_Ogre_Red'}],
    'chests': [{'actor': 'Box_Small', 'drop': 'Item_Apple'}, {'actor': 'Box_Small', 'drop': 'Item_Pear'}],
    'shrines': [{'internal_name': 'Shrine000'}],
    'region_names': [{'name': 'Somewhere'}],
    'meta': {'built': 1},
}


def drawn(names: list[str], fail: tuple[str, ...] = (), size: tuple[int, int] = (40, 20)) -> Source:
    """A made-up game with pictures of `names`; drawing one in `fail` breaks."""

    def draw(name: str) -> Image.Image:
        if name in fail:
            raise ValueError(f'{name} cut short')
        return Image.new('RGBA', size, (200, 100, 50, 255))

    return Source(frozenset(names), draw)


def built(assets: Path, source: Source) -> dict[str, str]:
    (assets / 'map_data.json').write_text(json.dumps(MAP_DATA))
    return pictures.save_all(source, assets, log=lambda m: None)


def test_a_marker_asks_for_its_chests_contents_or_else_its_own_kind():
    assert pictures.wanted(MAP_DATA) == [
        'Enemy_Ogre_Blue',
        'Enemy_Ogre_Blue_AllDay',
        'Enemy_Ogre_Red',
        'Item_Apple',
        'Item_Pear',
    ]


def test_a_variant_without_a_picture_of_its_own_has_its_base_kinds():
    have = frozenset({'Enemy_Ogre_Blue'})

    assert pictures.resolve('Enemy_Ogre_Blue', have) == 'Enemy_Ogre_Blue'
    assert pictures.resolve('Enemy_Ogre_Blue_AllDay_Night', have) == 'Enemy_Ogre_Blue'
    assert pictures.resolve('Enemy_Ogre_Green', have) is None


def test_a_name_on_its_own_never_stands_for_a_whole_family():
    assert pictures.resolve('Enemy_Ogre', frozenset({'Enemy'})) is None


def test_a_name_in_one_word_has_its_own_picture():
    assert pictures.resolve('IceBerry', frozenset({'IceBerry'})) == 'IceBerry'


def test_a_game_can_say_what_else_a_name_may_be_called():
    have = frozenset({'Enemy_Ogre_Junior', 'Enemy_Ogre_Middle'})

    def aliases(name: str) -> list[str]:
        return [name, name.replace('_Boss', ''), name.replace('_Boss', '_Junior')]

    assert pictures.resolve('Enemy_Ogre_Boss_Middle', have, aliases) == 'Enemy_Ogre_Middle'
    assert pictures.resolve('Enemy_Ogre_Boss', have, aliases) == 'Enemy_Ogre_Junior'


def test_each_picture_is_drawn_once_and_the_list_says_whose_it_is(tmp_path: Path):
    found = built(tmp_path, drawn(['Enemy_Ogre_Blue', 'Item_Apple']))

    assert found == {
        'Enemy_Ogre_Blue': 'Enemy_Ogre_Blue',
        'Enemy_Ogre_Blue_AllDay': 'Enemy_Ogre_Blue',
        'Item_Apple': 'Item_Apple',
    }
    assert sorted(p.name for p in (tmp_path / 'pictures').glob('*.webp')) == ['Enemy_Ogre_Blue.webp', 'Item_Apple.webp']
    meta = json.loads((tmp_path / 'pictures' / 'meta.json').read_text())
    assert meta['pictures'] == found and meta['built'] > 0


def test_a_big_picture_is_made_smaller_keeping_its_shape(tmp_path: Path):
    built(tmp_path, drawn(['Item_Apple'], size=(1280, 720)))

    with Image.open(tmp_path / 'pictures' / 'Item_Apple.webp') as img:
        assert img.size == (pictures.MAX_SIDE, 360)


def test_a_picture_that_cant_be_drawn_is_left_out(tmp_path: Path):
    said: list[str] = []
    (tmp_path / 'map_data.json').write_text(json.dumps(MAP_DATA))

    found = pictures.save_all(
        drawn(['Enemy_Ogre_Blue', 'Item_Apple'], fail=('Enemy_Ogre_Blue',)), tmp_path, said.append
    )

    assert found == {'Item_Apple': 'Item_Apple'}
    assert any('Enemy_Ogre_Blue cut short' in m for m in said)


def test_no_map_data_means_no_pictures(tmp_path: Path):
    assert pictures.save_all(drawn(['Item_Apple']), tmp_path, log=lambda m: None) == {}
