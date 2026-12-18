"""Building outfits.json from Tears of the Kingdom's game files: each armor piece with its upgrades and what they
cost, its set and effect, and where to get it (shops and armor chests). Made-up files, laid out as the game's are."""

import json
from pathlib import Path
from typing import Any

import pytest
from totk_outfit_files import MAP_DATA, PLACED, goods, outfit_romfs, shop
from totk_romfs import game_romfs

from hyrule_progress.games.totk import build_outfits, gamefiles
from hyrule_progress.games.totk.build_mapdata import Found
from hyrule_progress.games.totk.gamehash import mmh3


@pytest.fixture
def romfs(tmp_path: Path) -> gamefiles.Romfs:
    return gamefiles.Romfs(outfit_romfs(tmp_path / 'romfs'))


def built(romfs: gamefiles.Romfs, tmp_path: Path) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    lines: list[str] = []
    out = tmp_path / 'assets' / 'outfits.json'
    returned = build_outfits.build(romfs, Found(MAP_DATA, PLACED), out, 'USen', log=lines.append)
    return json.loads(out.read_text(encoding='utf-8')), returned, lines


def pieces(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {p['id']: p for s in data['sets'] for p in s['pieces']}


def test_each_piece_with_its_set_and_effect(romfs: gamefiles.Romfs, tmp_path: Path):
    data, returned, lines = built(romfs, tmp_path)

    assert returned == data
    assert data['lang'] == 'USen'
    assert [(s['name'], [p['id'] for p in s['pieces']]) for s in data['sets']] == [
        ('Hylian set', ['Armor_001_Head']),
        ('Tunic', ['Armor_003_Upper']),
        ('Gerudo jewelry', ['Armor_024_Head']),
    ]
    piece = pieces(data)
    assert [(p['name'], p['slot'], p['series'], p['sort'], p['effect'], p['price']) for p in piece.values()] == [
        ('Hylian Hood', 'head', 'Hylia', 0, 'Cold resistance', 50),
        ('Tunic', 'body', '', 1, 'Swim Faster', None),
        ('Diadem', 'head', '', 2, '', None),
    ]
    assert lines[-1] == 'outfits: 3 pieces in 3 sets; no source for 0: '


def test_a_piece_of_a_set_with_a_set_bonus(romfs: gamefiles.Romfs, tmp_path: Path):
    data, _, _ = built(romfs, tmp_path)

    assert {p['id']: p['bonus'] for p in pieces(data).values()} == {
        'Armor_001_Head': True,
        'Armor_003_Upper': False,
        'Armor_024_Head': False,
    }


def test_each_upgrade_level_with_what_it_takes(romfs: gamefiles.Romfs, tmp_path: Path):
    data, _, _ = built(romfs, tmp_path)

    assert pieces(data)['Armor_001_Head']['levels'] == [
        {'actor': 'Armor_001_Head', 'flag': mmh3('IsGet.Armor_001_Head'), 'mats': [], 'rupees': None},
        {
            'actor': 'Armor_002_Head',
            'flag': mmh3('IsGet.Armor_002_Head'),
            'mats': [['Item_PlantGet_O', 'Hyrule Herb', 3], ['Item_Ore_A', 'Item_Ore_A', 1]],
            'rupees': 10,
        },
    ]
    assert len(pieces(data)['Armor_003_Upper']['levels']) == 1


def test_where_each_piece_is_sold_or_found(romfs: gamefiles.Romfs, tmp_path: Path):
    data, _, lines = built(romfs, tmp_path)

    shopkeeper = {'type': 'shop', 'who': 'Shopkeeper', 'place': 'Hateno Village', 'points': [[0.0, 0, 0]]}
    piece = pieces(data)
    assert piece['Armor_001_Head']['sources'] == [
        {**shopkeeper, 'price': 55, 'currency': 'rupee', 'rebuy': False, 'later': False}
    ]
    assert piece['Armor_003_Upper']['sources'] == [
        {**shopkeeper, 'price': None, 'currency': 'rupee', 'rebuy': True, 'later': False},
        {
            'type': 'shop',
            'who': 'Bargainer Statue',
            'place': '',  # the statues are all over: no one place
            'points': [[1000, 0, 0], [2000, 0, 0]],
            'price': None,
            'currency': 'rupee',
            'rebuy': True,
            'later': False,
        },
    ]
    assert piece['Armor_024_Head']['sources'] == [
        {'type': 'chest', 'place': 'Lookout Landing', 'points': [[900.0, 0, 0]]},
        {**shopkeeper, 'price': None, 'currency': 'poe', 'rebuy': False, 'later': True},
    ]
    assert 'outfits: 4 shops sell armor' in lines


def test_the_inventory_picture_of_each_piece(romfs: gamefiles.Romfs, tmp_path: Path):
    data, _, lines = built(romfs, tmp_path)

    assert [p.get('icon') for p in pieces(data).values()] == [True, None, None]
    assert [p.name for p in (tmp_path / 'assets' / 'outfiticons').iterdir()] == ['Armor_001_Head.webp']
    assert any(line.startswith('outfits: no icon for Armor_003_Upper: ') for line in lines)
    assert f'outfits: 1 icons -> {tmp_path / "assets" / "outfiticons"}' in lines


def test_an_actor_pack_that_cant_be_read_is_reported(romfs: gamefiles.Romfs, tmp_path: Path):
    _, _, lines = built(romfs, tmp_path)

    assert 'outfits: cannot read Pack/Actor/Npc_Broken.pack.zs: not a SARC' in lines


def test_a_shopkeeper_who_stands_nowhere_still_sells(romfs: gamefiles.Romfs, tmp_path: Path):
    wanderer = shop(goods('Armor_001_Head'), goods('Armor_003_Upper'))
    files = {path: romfs.read(path) for path in romfs.files if path != 'Pack/ZsDic.pack.zs'}
    extended = gamefiles.Romfs(
        game_romfs(tmp_path / 'more', {**files, 'Pack/Actor/Npc_Wanderer_Field.pack.zs': wanderer})
    )

    data, _, _ = built(extended, tmp_path)

    sources = [s for p in pieces(data).values() for s in p['sources'] if s.get('who') == 'Wanderer']
    assert [(s['place'], s['points']) for s in sources] == [('', []), ('', [])]
