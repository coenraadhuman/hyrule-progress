"""Game text: a language's MSBT files read by name, and a quest log entry without the game's line-break padding."""

import pytest
from game_files import msbt, text

from hyrule_progress.core import gametext
from hyrule_progress.core.gametext import Messages, tidy


def test_quest_text_without_carriage_returns_or_runs_of_empty_lines():
    assert tidy('  Go to the shrine.\r\n\n\n\n\nThen report back.\n') == 'Go to the shrine.\n\nThen report back.'


def test_no_text_is_empty():
    assert tidy(None) == ''
    assert tidy('') == ''


ARCHIVE = {
    'ActorType/Npc.msbt': msbt({'Hoz_Name': text('Hoz')}),
    'ActorType/Item.msbt': msbt({'Apple_Name': text('Apple')}),
    'LocationMsg/Location.msbt': msbt({'Lookout': text('Lookout Landing')}),
    'LocationMsg/Dungeon.msbt': msbt({'Lookout': text('Deep Lookout'), 'Shrine': text('A shrine')}),
    'Layout/Title.bflyt': b'not text',
}


def test_the_game_text_of_a_language_by_file():
    messages = Messages('Mals/EUnl.sarc', ARCHIVE)

    assert messages.path == 'Mals/EUnl.sarc'
    assert messages.file('ActorType/Npc') == {'Hoz_Name': 'Hoz'}
    assert messages.file('ActorType/NotThere') == {}
    assert messages.merged('LocationMsg/Location', 'LocationMsg/Dungeon') == {
        'Lookout': 'Deep Lookout',
        'Shrine': 'A shrine',
    }


def test_every_file_in_a_folder_as_one():
    assert Messages('', ARCHIVE).folder('ActorType') == {'Hoz_Name': 'Hoz', 'Apple_Name': 'Apple'}


def test_each_file_is_read_once(monkeypatch: pytest.MonkeyPatch):
    reads = []
    monkeypatch.setattr(gametext, 'msbt', lambda data: reads.append(data) or {})
    messages = Messages('', ARCHIVE)

    messages.file('ActorType/Npc')
    messages.file('ActorType/Npc')

    assert len(reads) == 1
