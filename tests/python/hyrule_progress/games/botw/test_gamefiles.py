"""Reading Breath of the Wild's extracted folder: the base romfs with the DLC on top, packs, and AAMP parameter
files. Made-up files."""

from pathlib import Path

import pytest
from botw_romfs import ParamList, aamp, crc, extracted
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
