"""The language of a game's names and quests: the one picked in Settings, or else the PC port's."""

import pytest
from fake_games import FakeBotW

from hyrule_progress.core import language

GAME = FakeBotW()  # has USen and EUde; its PC port shows EUde


def test_a_language_picked_in_settings_is_used():
    assert language.effective(GAME, {'lang': 'USen'}, None) == 'USen'


@pytest.mark.parametrize('settings', [{}, {'lang': 'JPja'}])
def test_without_a_known_pick_the_pc_ports_language_is_used(settings: dict):
    assert language.effective(GAME, settings, {'path': '/games/botw'}) == 'EUde'


def test_info_says_what_was_picked_and_what_is_used():
    info = language.info(GAME, {'lang': 'USen'}, None, 'EUde')

    assert info == {
        'setting': 'USen',
        'game': 'EUde',
        'effective': 'USen',
        'built': 'EUde',
        'options': [['USen', 'English (US)'], ['EUde', 'Deutsch']],
    }


def test_info_says_auto_without_a_known_pick():
    assert language.info(GAME, {'lang': 'JPja'}, None, None)['setting'] == 'auto'


def test_choosing_a_language_keeps_it_in_the_settings():
    settings: dict = {}

    language.choose(GAME, settings, 'USen')

    assert settings == {'lang': 'USen'}


def test_choosing_auto_forgets_the_pick():
    settings = {'lang': 'USen'}

    language.choose(GAME, settings, 'auto')

    assert settings == {}


def test_choosing_an_unknown_language_is_refused():
    settings: dict = {}

    with pytest.raises(ValueError, match='Unknown language'):
        language.choose(GAME, settings, 'JPja')
    assert settings == {}
