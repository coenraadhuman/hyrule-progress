"""Reading Tears of the Kingdom's game files: TotK Recomp's romfs.bin, zstd with the game's dictionaries, SARC
archives, MSBT message files and BYML documents. Made-up files, laid out as the game's are."""

import ctypes
import sys
import types
from pathlib import Path

import pytest
from game_files import msbt, romfs, sarc, text, zs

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


def test_the_newest_version_of_a_file_is_the_one_read(tmp_path: Path):
    versions = {'RSDB/Table.Product.100.rstbl.byml.zs': zs(b'old'), 'RSDB/Table.Product.120.rstbl.byml.zs': zs(b'new')}
    rf = game_romfs(tmp_path / 'romfs', versions)

    assert rf.newest('RSDB/Table.Product.', '.rstbl.byml.zs') == 'RSDB/Table.Product.120.rstbl.byml.zs'


def test_the_game_text_of_a_language_is_read_by_file(tmp_path: Path):
    archive = sarc(
        {
            'ActorMsg/Npc.msbt': msbt({'Hoz_Name': text('Hoz')}),
            'LocationMsg/Location.msbt': msbt({'Lookout': text('Lookout Landing')}),
            'LocationMsg/Dungeon.msbt': msbt({'Lookout': text('Deep Lookout'), 'Shrine': text('A shrine')}),
        }
    )
    rf = game_romfs(tmp_path / 'romfs', {'Mals/EUnl.Product.120.sarc.zs': zs(archive, ZS_DICT)})

    text_ = rf.messages('EUnl')

    assert text_.path == 'Mals/EUnl.Product.120.sarc.zs'
    assert rf.messages('EUnl') is text_  # (read once)
    assert text_.file('ActorMsg/Npc') == {'Hoz_Name': 'Hoz'}
    assert text_.file('ActorMsg/NotThere') == {}
    assert text_.merged('LocationMsg/Location', 'LocationMsg/Dungeon') == {
        'Lookout': 'Deep Lookout',
        'Shrine': 'A shrine',
    }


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


def test_no_windows_locale_elsewhere(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delattr(ctypes, 'windll', raising=False)  # (as on Linux and macOS)

    assert gamelang.windows_locale() is None


def fake_windows(monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    def refuse(buf: object, size: int) -> int:
        raise error

    kernel32 = types.SimpleNamespace(GetUserDefaultLocaleName=refuse)
    ctypes = types.SimpleNamespace(
        create_unicode_buffer=lambda size: None, windll=types.SimpleNamespace(kernel32=kernel32)
    )
    monkeypatch.setitem(sys.modules, 'ctypes', ctypes)


def test_a_windows_that_wont_say_its_locale_has_none(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture):
    fake_windows(monkeypatch, OSError('access denied'))

    assert gamelang.windows_locale() is None
    assert 'access denied' in caplog.text


def test_a_bug_in_asking_windows_is_not_hidden(monkeypatch: pytest.MonkeyPatch):
    fake_windows(monkeypatch, TypeError('wrong argument'))

    with pytest.raises(TypeError):
        gamelang.windows_locale()
