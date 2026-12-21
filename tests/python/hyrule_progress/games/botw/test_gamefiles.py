"""Reading Breath of the Wild's extracted folder: the base romfs with the DLC on top, packs, and AAMP parameter
files. Made-up files."""

from pathlib import Path

import pytest
from botw_romfs import ParamList, aamp, crc, extracted, game_data, message_pack
from game_files import Typed, sarc

from hyrule_progress.games.botw.gamefiles import Romfs
from hyrule_progress.games.botw.gamefiles import aamp as read_aamp


@pytest.fixture
def rf(tmp_path: Path) -> Romfs:
    files = {
        'romfs/Map/Static.smubin': b'base',
        'romfs/Map/Only.smubin': b'only in the base',
        'aoc1/Map/Static.smubin': b'dlc',
        'romfs/Pack/Title.pack': sarc({'a.txt': b'A'}),
    }
    return Romfs(extracted(tmp_path / 'extracted', files))


def test_the_dlc_copy_of_a_file_wins_unless_asked_for_the_base(rf: Romfs):
    assert rf.read('Map/Static.smubin') == b'dlc'
    assert rf.read('Map/Static.smubin', dlc=False) == b'base'
    assert rf.read('Map/Only.smubin') == b'only in the base'
    assert not rf.exists('Map/Missing.smubin')
    with pytest.raises(FileNotFoundError):
        rf.read('Map/Missing.smubin')


def test_the_game_files_as_they_are_without_the_dlc(rf: Romfs):
    plain = rf.without_dlc()

    assert plain.read('Map/Static.smubin') == b'base'
    assert (bool(rf.aoc), plain.aoc) == (True, [])


def test_without_the_dlc_the_base_packs_are_read_once_and_never_the_dlcs(tmp_path: Path):
    files = {'romfs/Pack/Title.pack': sarc({'a.txt': b'base'}), 'aoc1/Pack/Title.pack': sarc({'a.txt': b'dlc'})}
    rf = Romfs(extracted(tmp_path / 'extracted', files))
    assert (rf.pack('Pack/Title.pack'), rf.pack('Pack/Title.pack', dlc=False)) == (
        {'a.txt': b'dlc'},
        {'a.txt': b'base'},
    )
    (rf.base / 'Pack/Title.pack').unlink()

    assert rf.without_dlc().pack('Pack/Title.pack') == {'a.txt': b'base'}


def test_lists_the_base_files_and_reads_a_pack_once(rf: Romfs):
    assert rf.glob('Map/*.smubin') == ['Map/Only.smubin', 'Map/Static.smubin']
    assert rf.pack('Pack/Title.pack') == {'a.txt': b'A'}
    (rf.base / 'Pack/Title.pack').unlink()
    assert rf.pack('Pack/Title.pack') == {'a.txt': b'A'}


def test_aamp_objects_by_name_hash_from_every_list():
    inner = ParamList({'Inner': {'Name': 'Armor_001_Upper', 'Count': -2}})
    root = ParamList({'Header': {'On': True, 'Rate': 0.5, 'Hash': Typed(17, 7), 'Vector': Typed(3, 1)}}, [inner])

    objects = read_aamp(aamp(root))

    assert objects[crc('Header')] == {crc('On'): True, crc('Rate'): 0.5, crc('Hash'): 7, crc('Vector'): None}
    assert objects[crc('Inner')] == {crc('Name'): 'Armor_001_Upper', crc('Count'): -2}


@pytest.fixture
def boot(tmp_path: Path) -> Romfs:
    files = {
        'romfs/Pack/Bootup.pack': sarc({'GameData/gamedata.ssarc': game_data(['IsGet_Apple'], ['Count'])}),
        'romfs/Pack/Bootup_USen.pack': message_pack({'ActorType/Item': {'Apple_Name': 'Apple'}}),
    }
    return Romfs(extracted(tmp_path / 'extracted', files))


def test_the_game_text_falls_back_to_english_and_is_read_once(boot: Romfs):
    text, lang = boot.messages('EUde')

    assert lang == 'USen'
    assert text.file('ActorType/Item') == {'Apple_Name': 'Apple'}
    assert boot.messages('EUde')[0] is text


def test_no_game_text_at_all_is_an_error(rf: Romfs):
    with pytest.raises(FileNotFoundError, match='Bootup_<language>'):
        rf.messages('USen')


def test_the_save_flags_by_data_type_read_once(boot: Romfs):
    assert boot.flags() == {'IsGet_Apple': 'bool_data', 'Count': 's32_data'}
    assert boot.flags() is boot.flags()
