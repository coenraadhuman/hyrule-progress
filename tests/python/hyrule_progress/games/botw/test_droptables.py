"""Breath of the Wild's drop tables (an actor pack's Actor/DropTable/*.bdrop): each table by name, with the items it
can drop. Made-up packs."""

from pathlib import Path

from botw_romfs import drop_table
from game_files import sarc

from hyrule_progress.games.botw import droptables
from hyrule_progress.games.botw.gamefiles import Romfs


def test_each_table_with_its_items():
    files = {'Actor/DropTable/Chest.bdrop': drop_table({'Normal': ['Item_A', 'Item_B'], 'Rare': ['Item_B']})}

    assert droptables.tables(files) == {'Normal': ['Item_A', 'Item_B'], 'Rare': ['Item_B']}


def test_a_pack_without_a_drop_table_has_none():
    assert droptables.tables({'Actor/Plain.bxml': b''}) == {}


def test_a_pack_missing_or_unreadable_has_no_files(tmp_path: Path):
    (tmp_path / 'romfs/Actor/Pack').mkdir(parents=True)
    (tmp_path / 'romfs/Actor/Pack/Broken.sbactorpack').write_bytes(b'not an archive')
    (tmp_path / 'romfs/Actor/Pack/Good.sbactorpack').write_bytes(sarc({'Actor/Plain.bxml': b''}))
    rf = Romfs(tmp_path)

    assert [droptables.pack(rf, a) for a in ('Missing', 'Broken', 'Good')] == [{}, {}, {'Actor/Plain.bxml': b''}]
