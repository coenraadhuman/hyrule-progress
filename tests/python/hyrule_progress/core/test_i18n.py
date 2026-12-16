"""The page's own words: the core's, the game's on top, and the Windows texts made right for other systems."""

import json
from pathlib import Path

import pytest
from fake_games import FakeBotW

from hyrule_progress.core.i18n import ui_strings

PROMPT = 'Windows may ask once to allow the app on private networks.'
HINT = "If it doesn't open, allow the app in this PC's firewall."


@pytest.fixture(autouse=True)
def core_words(page: Path):
    """The core's firewall words, as the page's own English has them."""
    (page / 'i18n' / 'USen.json').write_text(json.dumps({'share.firewall': PROMPT, 'share.firewall.linux': HINT}))


def game_with_words(tmp_path: Path, words: dict) -> FakeBotW:
    (tmp_path / 'i18n').mkdir()
    (tmp_path / 'i18n' / 'USen.json').write_text(json.dumps(words))
    return type('WordyBotW', (FakeBotW,), {'web': tmp_path})()


def test_elsewhere_the_firewall_prompt_becomes_the_hint(tmp_path: Path, monkeypatch):
    monkeypatch.setattr('hyrule_progress.core.i18n.WINDOWS', False)
    game = game_with_words(tmp_path, {'lan.note': f'Open it. {PROMPT}', 'run': 'Start fake.exe'})

    words = ui_strings('USen', game)['strings']

    assert words['share.firewall'] == HINT
    assert words['lan.note'] == f'Open it. {HINT}'
    assert words['run'] == f'Start {game.exe}'


def test_on_windows_the_words_are_as_written(tmp_path: Path, monkeypatch):
    monkeypatch.setattr('hyrule_progress.core.i18n.WINDOWS', True)
    game = game_with_words(tmp_path, {'run': 'Start fake.exe'})

    words = ui_strings('USen', game)['strings']

    assert (words['share.firewall'], words['run']) == (PROMPT, 'Start fake.exe')


@pytest.mark.parametrize(('own', 'firewall'), [({'lan.note': None}, HINT), ({'share.firewall.linux': None}, PROMPT)])
def test_words_a_game_leaves_out_are_left_alone(tmp_path: Path, monkeypatch, own: dict, firewall: str):
    monkeypatch.setattr('hyrule_progress.core.i18n.WINDOWS', False)

    words = ui_strings('USen', game_with_words(tmp_path, own))['strings']

    assert words['share.firewall'] == firewall
