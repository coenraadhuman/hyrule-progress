"""Where the map build finds its files when they differ: the text in another language, the DLC's Static.smubin,
files the game files don't have, and the command line. Made-up files."""

import shutil
import sys
from pathlib import Path

import botw_world as world
import pytest
from botw_map_files import FLAGS, SECTION_A1, SECTION_B2, STATIC, bootup, map_files, section, titlebg
from botw_romfs import game_data, message_pack
from game_files import byml, sarc

from hyrule_progress.games.botw import build_mapdata
from hyrule_progress.games.botw.gamefiles import Romfs


def build(extracted: Path, tmp_path: Path, lang: str = 'USen') -> dict:
    return build_mapdata.build(Romfs(extracted), tmp_path / 'assets' / 'map_data.json', lang, log=lambda m: None)


def test_text_in_english_when_the_language_is_missing(tmp_path: Path):
    texts = message_pack({'StaticMsg/LocationMarker': {'Tower01': 'Tower One'}})
    extracted = map_files(tmp_path / 'extracted', {'romfs/Pack/Bootup_USen.pack': texts})

    data = build(extracted, tmp_path, 'JPja')

    assert data['meta']['lang'] == 'USen'
    assert [s['display_name'] for s in data['shrines']][:2] == ['Dungeon000', 'Dungeon001']
    assert data['towers'][0]['display_name'] == 'Tower One'


def test_no_text_at_all_is_an_error(tmp_path: Path):
    extracted = map_files(tmp_path / 'extracted', {'romfs/Pack/Bootup_USen.pack': b''})

    with pytest.raises(FileNotFoundError, match='Bootup_<language>'):
        build(extracted, tmp_path)


def test_the_dlc_copy_of_static_smubin_wins(tmp_path: Path):
    dlc = {'LocationMarker': [m for m in STATIC['LocationMarker'] if m.get('Icon') == 'Tower']}
    extracted = map_files(tmp_path / 'extracted', {'aoc1/Map/MainField/Static.smubin': byml(dlc)})

    data = build(extracted, tmp_path)

    assert (len(data['shrines']), len(data['towers']), data['koroks']) == (0, 1, [])


def test_the_shrines_and_chests_only_the_dlc_adds_are_marked(tmp_path: Path):
    shrines = [m for m in STATIC['LocationMarker'] if m.get('MessageID') != 'Dungeon120']
    chests = [o for o in SECTION_A1 if o['HashId'] != 36]
    base = {
        'romfs/Pack/Bootup.pack': bootup({**STATIC, 'LocationMarker': shrines}),
        'romfs/Pack/TitleBG.pack': titlebg(chests),
    }
    dlc = {
        'aoc1/Map/MainField/Static.smubin': byml(STATIC),
        'aoc1/Map/MainField/A-1/A-1_Static.smubin': section(SECTION_A1),
    }
    extracted = map_files(tmp_path / 'extracted', base | dlc)

    data = build(extracted, tmp_path)

    assert [s['internal_name'] for s in data['shrines'] if s.get('dlc')] == ['Dungeon120']
    assert [c.get('drop') for c in data['treasure_chests'] if c.get('dlc')] == ['Obj_AncientArrow_A_01']
    assert data['meta']['dlc'] is True


def test_a_master_mode_chest_is_not_marked_as_the_dlcs(tmp_path: Path):
    hard = world.actor(
        'TBox_Field_Wood', 36, world.near(world.CHEST_AT, 500), IsHardModeActor=True, DropActor='Item_Fruit_A'
    )
    chests = [o for o in SECTION_A1 if o['HashId'] != 36]
    dlc = {'aoc1/Map/MainField/A-1/A-1_Static.smubin': section([*chests, hard])}
    extracted = map_files(tmp_path / 'extracted', {'romfs/Pack/TitleBG.pack': titlebg(chests)} | dlc)

    data = build(extracted, tmp_path)

    assert [c for c in data['treasure_chests'] if c.get('dlc')] == []


def test_without_the_dlc_nothing_is_marked(tmp_path: Path):
    extracted = map_files(tmp_path / 'extracted')
    shutil.rmtree(extracted / 'aoc1')

    data = build(extracted, tmp_path)

    assert [k for k, v in data.items() if isinstance(v, list) and any(o.get('dlc') for o in v)] == []
    assert data['meta']['dlc'] is False


def test_no_region_names_without_their_file(tmp_path: Path):
    boot = sarc({'GameData/gamedata.ssarc': game_data(FLAGS, []), 'Map/MainField/Static.smubin': byml(STATIC)})
    extracted = map_files(tmp_path / 'extracted', {'romfs/Pack/Bootup.pack': boot})

    assert build(extracted, tmp_path)['region_names'] == []


def test_no_great_fairy_fountain_without_its_fairy(tmp_path: Path):
    objs = [o for o in SECTION_B2 if not o['UnitConfigName'].startswith('Npc_DressFairy')]
    pack = sarc({'Map/MainField/B-2/B-2_Static.smubin': section(objs)})
    extracted = map_files(tmp_path / 'extracted', {'aoc1/Pack/AocMainField.pack': pack})

    data = build(extracted, tmp_path)

    # (GreatFairyBeforeRevival says nothing of which fairy it is: no save flag to track it by)
    assert data['great_fairies'] == []


def test_an_actor_without_a_place_is_left_out(tmp_path: Path):
    nowhere = world.actor('TBox_Field_Wood', 32, None, DropActor='Item_Fruit_A')  # (a flag of its own: a chest)
    pack = sarc({'Map/MainField/B-2/B-2_Static.smubin': section([*SECTION_B2, nowhere])})
    extracted = map_files(tmp_path / 'extracted', {'aoc1/Pack/AocMainField.pack': pack})

    data = build(extracted, tmp_path)

    assert [o.get('drop') for o in data['treasure_chests']] == [
        'Item_Fruit_A',
        'Item_Unnamed',
        None,
        'Obj_AncientArrow_A_01',
    ]
    assert [d['actor'] for d in data['dragons']] == ['Enemy_Dragon_Farosh']


def test_a_dragon_without_its_drop_table_and_with_two_routes(tmp_path: Path):
    far = [[9000.0, 100.0, 9000.0], [9100.0, 100.0, 9000.0]]
    rails = [*world.RAILS, world.rail(504, 'Dragon_Farosh_Route_C', *far)]
    files = {
        'romfs/Actor/Pack/Enemy_Dragon_Farosh.sbactorpack': b'',
        'romfs/Map/MainField/C-3/C-3_Dynamic.smubin': section(world.DRAGONS, rails),
    }
    extracted = map_files(tmp_path / 'extracted', files)

    dragons = build(extracted, tmp_path)['dragons']

    assert [(d['drops'], d['position']['x'], 'route' in d) for d in dragons] == [([], 5000, True), ([], 9000, False)]


def test_the_command_line_builds_into_the_folder_given(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    extracted = map_files(tmp_path / 'extracted')
    out = tmp_path / 'out' / 'map_data.json'
    monkeypatch.setattr(sys, 'argv', ['build_mapdata', '--extracted', str(extracted), '--out', str(out)])

    build_mapdata.main()

    assert out.is_file()


def test_the_command_line_wants_an_extracted_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(sys, 'argv', ['build_mapdata', '--extracted', str(tmp_path)])

    with pytest.raises(SystemExit, match='no romfs inside'):
        build_mapdata.main()
