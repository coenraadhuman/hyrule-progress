"""Reading Tears of the Kingdom's game files: TotK Recomp's romfs.bin, zstd with the game's dictionaries, SARC
archives, MSBT message files and BYML documents. Made-up files, laid out as the game's are."""

from pathlib import Path

import pytest
from game_files import romfs, sarc, zs

from hyrule_progress.games.totk import gamefiles, gamelang

PACK_DICT = b'pack dictionary: actor component params ' * 4
ZS_DICT = b'zs dictionary: messages and tables ' * 4


def game_romfs(folder: Path, extra: dict[str, bytes] | None = None) -> gamefiles.Romfs:
    dictionaries = sarc({'pack.zsdic': PACK_DICT, 'zs.zsdic': ZS_DICT})
    files = {
        'Pack/ZsDic.pack.zs': zs(dictionaries),
        'System/Resource/plain.txt': b'not compressed',
        'Pack/Actor/Npc_Shop.pack.zs': zs(b'the shop pack', PACK_DICT),
        'Mals/USen.Product.110.sarc.zs': zs(b'the messages', ZS_DICT),
        'Mals/EUde.Product.110.sarc.zs': zs(b'die Nachrichten', ZS_DICT),
        'Banc/MainField/A-1_Static.bcett.byml.zs': zs(b'placed actors'),  # no dictionary of its own here
        **(extra or {}),
    }
    return gamefiles.Romfs(romfs(folder, files))


def test_the_romfs_reads_files_out_of_romfs_bin(tmp_path: Path):
    rf = game_romfs(tmp_path / 'romfs')

    assert rf.read('System/Resource/plain.txt') == b'not compressed'
    assert rf.read('Pack/Actor/Npc_Shop.pack.zs') == b'the shop pack'
    assert rf.read('Mals/USen.Product.110.sarc.zs') == b'the messages'
    assert rf.read('Banc/MainField/A-1_Static.bcett.byml.zs') == b'placed actors'
    assert rf.find('Mals/', '.sarc.zs') == ['Mals/EUde.Product.110.sarc.zs', 'Mals/USen.Product.110.sarc.zs']


def test_a_file_that_wont_decompress_is_an_error(tmp_path: Path):
    rf = game_romfs(tmp_path / 'romfs', {'Broken.zs': b'not zstd at all'})

    with pytest.raises(ValueError, match=r'cannot decompress Broken\.zs'):
        rf.read('Broken.zs')


def test_the_game_text_languages_are_the_ones_the_files_have(tmp_path: Path):
    rf = game_romfs(tmp_path / 'romfs', {'Mals/XXzz.Product.110.sarc.zs': b''})

    assert gamelang.available(rf) == ['EUde', 'USen']


def test_the_windows_locale_is_asked_of_windows(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gamelang.os, 'name', 'nt')
    monkeypatch.setattr(gamelang, 'windows_locale', lambda: 'it-IT')

    assert gamelang.system_locale() == 'it-IT'


def test_no_windows_locale_elsewhere():
    assert gamelang.windows_locale() is None
