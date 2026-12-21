"""Building outfits.json from Breath of the Wild's game files: each armor piece with its upgrade levels, set and
effect, and where to get it (shops, mannequins, chests, shrine chests, quests and people's gifts), with its inventory
icon. Made-up files, laid out as the game's are."""

import json
import shutil
import sys
from pathlib import Path

import botw_map_files
import pytest
from botw_map_files import map_files, marker
from botw_outfit_files import SHOP_AT, dlc_rebuy, shop, shrine
from botw_romfs import crc

from hyrule_progress.games.botw import build_outfits
from hyrule_progress.games.botw.gamefiles import Romfs
from hyrule_progress.games.botw.mapsections import placed_actors


def built(extracted: Path, tmp_path: Path) -> tuple[dict, list[str]]:
    lines: list[str] = []
    data = build_outfits.build(Romfs(extracted), tmp_path / 'assets' / 'outfits.json', 'USen', log=lines.append)
    assert json.loads((tmp_path / 'assets' / 'outfits.json').read_text(encoding='utf-8')) == data
    return data, lines


def pieces(data: dict) -> dict[str, dict]:
    return {p['id']: p for s in data['sets'] for p in s['pieces']}


def test_the_dlcs_armor_is_marked(extracted: Path, tmp_path: Path):
    dlc_rebuy(extracted)

    data, _ = built(extracted, tmp_path)

    assert [i for i, p in pieces(data).items() if p.get('dlc')] == ['Armor_175_Lower']


def test_without_the_dlc_its_armor_is_left_out(extracted: Path, tmp_path: Path):
    dlc_rebuy(extracted)
    shutil.rmtree(extracted / 'aoc1')

    data, _ = built(extracted, tmp_path)

    assert 'Armor_175_Lower' not in pieces(data)
    assert 'Armor_170_Head' in pieces(data)


def test_the_sets_in_the_game_order(extracted: Path, tmp_path: Path):
    data, lines = built(extracted, tmp_path)

    sets = [(s['name'], [p['id'] for p in s['pieces']]) for s in data['sets']]
    assert sets == [
        ('Hylian', ['Armor_001_Upper', 'Armor_001_Head']),
        ("Champion's Tunic", ['Armor_116_Upper']),
        ('Ancient Helm', ['Armor_005_Head']),
        ('Divine Helm', ['Armor_181_Head']),
        ('Cap of the Wind', ['Armor_200_Head']),
        ('Phantom', ['Armor_170_Head', 'Armor_175_Lower']),
    ]
    assert lines[-1] == 'outfits: 8 pieces in 6 sets; no source for 0: '
    assert data['lang'] == 'USen'


def test_a_piece_with_its_upgrades_and_their_materials(extracted: Path, tmp_path: Path):
    data, _ = built(extracted, tmp_path)

    tunic = pieces(data)['Armor_001_Upper']
    assert {k: v for k, v in tunic.items() if k not in ('levels', 'sources')} == {
        'id': 'Armor_001_Upper',
        'name': 'Hylian Tunic',
        'slot': 'body',
        'series': 'Hylia',
        'sort': 10,
        'effect': '',
        'bonus': True,
        'price': 70,
        'icon': True,
    }
    assert tunic['levels'] == [
        {'actor': 'Armor_001_Upper', 'flag': crc('IsGet_Armor_001_Upper'), 'mats': []},
        {
            'actor': 'Armor_002_Upper',
            'flag': crc('IsGet_Armor_002_Upper'),
            'mats': [['Item_Ore_A', 'Amber', 3], ['Item_Mystery', 'Item_Mystery', 1]],
        },
    ]


def test_effects_by_name(extracted: Path, tmp_path: Path):
    data, _ = built(extracted, tmp_path)

    effects = {k: p['effect'] for k, p in pieces(data).items() if p['effect']}
    assert effects == {'Armor_116_Upper': 'Master Sword Beam Up', 'Armor_200_Head': 'Cold Resistance'}


def test_where_to_get_each_piece_first_time_sources_first(extracted: Path, tmp_path: Path):
    data, _ = built(extracted, tmp_path)

    sources = {k: [(s['type'], s.get('who') or s.get('text'), s.get('place')) for s in p['sources']]
               for k, p in pieces(data).items()}  # fmt: skip
    assert sources == {
        'Armor_001_Upper': [('chest', None, 'Lookout Point'), ('shop', 'Shopkeeper', 'Kakariko Village')],
        'Armor_001_Head': [('shop', 'Rhondson', 'Dueling Peaks Stable')],
        'Armor_116_Upper': [('quest', 'Main Quest', None), ('shop', 'Shopkeeper', 'Kakariko Village')],
        'Armor_005_Head': [('gift', 'Shopkeeper', 'Kakariko Village'), ('shrine', None, 'Oman Au Shrine')],
        'Armor_181_Head': [('amiibo', None, None), ('shrine', None, 'Dungeon006')],
        'Armor_200_Head': [
            ('amiibo', None, None),
            ('shop', 'Rhondson', 'Dueling Peaks Stable'),
            ('shop', 'Shopkeeper', 'Kakariko Village'),  # (only once you've found it: last)
        ],
        'Armor_170_Head': [('chest', None, 'Lookout Point')],
        'Armor_175_Lower': [('shop', 'Traveller', 'Dueling Peaks Stable')],
    }  # fmt: skip


def test_shop_prices_points_and_restocks(extracted: Path, tmp_path: Path):
    data, _ = built(extracted, tmp_path)

    shops = {k: [(s['price'], s['rebuy'], s['points']) for s in p['sources'] if s['type'] == 'shop']
             for k, p in pieces(data).items()}  # fmt: skip
    assert shops['Armor_001_Upper'] == [(80, False, [[3150, 400, 3000]])]
    assert shops['Armor_001_Head'] == [(None, False, [[3800, 0, 3900]])]
    assert shops['Armor_200_Head'] == [(None, False, [[3800, 0, 3900]]), (None, True, [[3150, 400, 3000]])]
    assert pieces(data)['Armor_005_Head']['sources'][0]['points'] == [[3150, 400, 3000]]
    assert pieces(data)['Armor_116_Upper']['sources'][0] == {'type': 'quest', 'quest': 'Qst_Main', 'text': 'Main Quest'}
    assert pieces(data)['Armor_181_Head']['sources'][1]['points'] == [[4000, 0, 0]]


def test_inventory_icons_written_when_they_can_be_read(extracted: Path, tmp_path: Path):
    data, lines = built(extracted, tmp_path)

    icons = tmp_path / 'assets' / 'outfiticons'
    assert sorted(p.name for p in icons.iterdir()) == ['Armor_001_Upper.webp', 'Armor_200_Head.webp']
    assert [k for k, p in pieces(data).items() if p.get('icon')] == ['Armor_001_Upper', 'Armor_200_Head']
    assert 'outfits: no icon for Armor_116_Upper: IndexError: list index out of range' in lines
    assert all('iconActor' not in p for p in pieces(data).values())


def test_an_unreadable_actor_pack_is_reported_and_left_out(extracted: Path, tmp_path: Path):
    _, lines = built(extracted, tmp_path)

    assert lines[:2] == ['outfits: no shop list in Npc_Broken: ValueError: not a SARC', 'outfits: 5 shops sell armor']


def test_a_source_not_on_the_map_has_no_points(tmp_path: Path):
    files = {
        'romfs/Actor/Pack/Npc_oasis050_3.sbactorpack': shop('Npc_oasis050_3', [('Armor_175_Lower', False, 0)]),
        'aoc1/Pack/Dungeon998.pack': shrine('Dungeon998', 'Armor_175_Lower'),
    }
    extracted = map_files(tmp_path / 'extracted', files)

    data, _ = built(extracted, tmp_path)

    sources = [(s['type'], s.get('who'), s['place'], s['points']) for s in pieces(data)['Armor_175_Lower']['sources']]
    assert sources == [
        ('shrine', None, 'Dungeon998', []),
        ('shop', 'Rhondson', '', []),
        ('shop', 'Traveller', 'Dueling Peaks Stable', [[3900, 0, 3900]]),
    ]


def test_a_shop_high_above_its_town_is_named_after_the_town(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    lookout_beside_the_shop = marker('Lookout', None, [SHOP_AT[0], SHOP_AT[1], SHOP_AT[2] + 60])
    monkeypatch.setitem(botw_map_files.STATIC, 'LocationPointer', [lookout_beside_the_shop])
    extracted = map_files(tmp_path / 'extracted')

    data, _ = built(extracted, tmp_path)

    assert pieces(data)['Armor_001_Upper']['sources'][-1]['place'] == 'Kakariko Village'


def test_takes_the_placed_actors_it_is_given(extracted: Path, tmp_path: Path):
    objs = [
        o for o in placed_actors(Romfs(extracted), log=lambda m: None) if not o['UnitConfigName'].startswith('TBox_')
    ]

    data = build_outfits.build(Romfs(extracted), tmp_path / 'outfits.json', log=lambda m: None, objs=objs)

    assert [s['type'] for s in pieces(data)['Armor_001_Upper']['sources']] == ['shop']


def test_the_command_line(tmp_path: Path, extracted: Path, monkeypatch: pytest.MonkeyPatch):
    out = tmp_path / 'out' / 'outfits.json'
    monkeypatch.setattr(sys, 'argv', ['build_outfits', '--extracted', str(extracted), '--out', str(out)])
    build_outfits.main()
    assert out.is_file()

    monkeypatch.setattr(sys, 'argv', ['build_outfits', '--extracted', str(tmp_path)])
    with pytest.raises(SystemExit, match='no romfs inside'):
        build_outfits.main()
