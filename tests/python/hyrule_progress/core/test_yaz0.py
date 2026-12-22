"""Yaz0, read by oead's decoder and by the app's own: made-up files, laid out as the game's are."""

import struct
import sys

import pytest

from hyrule_progress.core import yaz0
from hyrule_progress.core.yaz0 import MAGIC


def packed(size: int, body: bytes) -> bytes:
    return MAGIC + struct.pack('>I', size) + bytes(8) + body


@pytest.fixture(params=['compiled', 'python'])
def decoder(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test reads Yaz0 with oead's decoder, and again with the app's own (where oead isn't built)."""
    if request.param == 'compiled':
        pytest.importorskip('oead')
    else:
        monkeypatch.setattr(yaz0, 'COMPILED', None)


def test_oead_decodes_yaz0_where_it_is_installed():
    pytest.importorskip('oead')

    assert yaz0.compiled() is not None


def test_a_damaged_yaz0_file_is_refused_as_any_damaged_file_is():
    pytest.importorskip('oead')

    with pytest.raises(ValueError, match='damaged Yaz0'):
        yaz0.decompress(b'Yaz0....')


def test_without_oead_the_apps_own_decoder_reads_yaz0(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setitem(sys.modules, 'oead', None)

    assert yaz0.compiled() is None


@pytest.mark.usefixtures('decoder')
def test_what_isnt_yaz0_comes_back_as_it_is():
    assert yaz0.decompress(b'SARC data') == b'SARC data'


@pytest.mark.usefixtures('decoder')
def test_eight_literal_bytes_are_copied():
    assert yaz0.decompress(packed(8, b'\xff' + b'abcdefgh')) == b'abcdefgh'


@pytest.mark.usefixtures('decoder')
def test_a_short_back_reference_repeats_what_came_before():
    # 'ab' as literals, then 6 bytes from 2 back: the copy overlaps itself
    assert yaz0.decompress(packed(8, b'\xc0' + b'ab' + b'\x40\x01')) == b'abababab'


@pytest.mark.usefixtures('decoder')
def test_back_references_copy_earlier_bytes():
    # 'abcd', then 3 bytes from 4 back, then 18 (a long reference: its length in a third byte) from 1 back
    data = packed(25, b'\xf0' + b'abcd' + b'\x10\x03' + b'\x00\x00\x00')

    assert yaz0.decompress(data) == b'abcdabc' + b'c' * 18


@pytest.mark.usefixtures('decoder')
def test_a_group_of_eight_can_mix_literals_and_a_reference():
    # 7 literals, then 3 bytes from 1 back: the eighth bit of the code byte
    assert yaz0.decompress(packed(10, b'\xfe' + b'abcdefg' + b'\x10\x00')) == b'abcdefgggg'
