"""Game text as the app shows it: a quest log entry without the game's line-break padding."""

from hyrule_progress.core.gametext import tidy


def test_quest_text_without_carriage_returns_or_runs_of_empty_lines():
    assert tidy('  Go to the shrine.\r\n\n\n\n\nThen report back.\n') == 'Go to the shrine.\n\nThen report back.'


def test_no_text_is_empty():
    assert tidy(None) == ''
    assert tidy('') == ''
