"""Reading the file formats both games use: SARC archives (inside Yaz0), MSBT message files and BYML documents.
Made-up files, laid out as the games' are."""

import math
import struct

import pytest
from game_files import Typed, byml, msbt, sarc, text

from hyrule_progress.core import gamefiles
from hyrule_progress.core.yaz0 import MAGIC


def packed(size: int, body: bytes) -> bytes:
    return MAGIC + struct.pack('>I', size) + bytes(8) + body


def test_a_sarc_archive_gives_its_files_by_name():
    archive = sarc({'Component/Shop.byml': b'goods', 'a.msbt': b'x' * 9}, unnamed={0xBEEF: b'hashed'})

    assert gamefiles.sarc(archive) == {'Component/Shop.byml': b'goods', 'a.msbt': b'x' * 9, '0000beef': b'hashed'}


def test_what_isnt_a_sarc_archive_is_refused():
    with pytest.raises(ValueError, match='not a SARC'):
        gamefiles.sarc(packed(8, b'\xff' + b'abcdefgh'))


def test_message_text_comes_without_its_control_tags():
    messages = msbt(
        {
            'Name': text('Hyrule ', (0x0E, 0, 3, 4, 0x41, 0x42), 'Castle', (0x0F, 0, 3), '!'),
            'Empty': text(),
            'Cut': text('Zonai', (0x0E,)),  # a tag cut off by the end of the text: the reader stops there
        },
        extra_labels={'Missing': 9},
    )

    assert gamefiles.msbt(messages) == {'Name': 'Hyrule Castle!', 'Empty': '', 'Cut': 'Zonai'}


def test_what_isnt_a_message_file_is_refused():
    with pytest.raises(ValueError, match='not MSBT'):
        gamefiles.msbt(b'MsgPrjBn' + bytes(24))


def test_a_byml_document_becomes_python_values():
    doc = {
        'Name': 'Shrine',
        'Count': -3,
        'Scale': 1.5,
        'Open': True,
        'Gone': None,
        'Trans': [1.0, 2.0, 3.0],
        'Nested': [{'Hash': Typed(0xD3, 4000000000)}, []],
        'Big': Typed(0xD4, -(1 << 40)),
        'Huge': Typed(0xD5, 1 << 63),
        'Exact': Typed(0xD6, math.pi),
        'Other': Typed(0xE0, 7),
    }

    assert gamefiles.byml(byml(doc)) == {
        **doc,
        'Nested': [{'Hash': 4000000000}, []],
        'Big': -(1 << 40),
        'Huge': 1 << 63,
        'Exact': math.pi,
        'Other': 7,
    }


def test_an_empty_byml_document_is_none():
    assert gamefiles.byml(byml(None)) is None
    assert gamefiles.byml(byml([])) == []


def test_a_hash_keyed_byml_node_is_refused():
    doc = bytearray(byml({'Hashes': {}}))
    doc[doc.rindex(b'\xc1\x00\x00\x00')] = 0x20  # the inner dict, as a hash dict

    with pytest.raises(ValueError, match='unsupported BYML node 0x20'):
        gamefiles.byml(bytes(doc))
