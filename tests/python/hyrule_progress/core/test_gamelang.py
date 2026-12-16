"""The languages both games share: locale tags to game codes, and the user's locale."""

import pytest

from hyrule_progress.core import gamelang


def us_unless_british(region):
    return 'EUen' if region == 'GB' else 'USen'


@pytest.mark.parametrize(
    ('tag', 'code'),
    [
        ('de-DE', 'EUde'),
        ('en-GB', 'EUen'),
        ('en_US', 'USen'),
        ('fr_CA', 'USfr'),
        ('fr-FR', 'EUfr'),
        ('es-419', 'USes'),
        ('es-MX', 'USes'),
        ('es-ES', 'EUes'),
        ('pt-PT', 'USpt'),
        ('zh-Hant', 'TWzh'),
        ('zh-HK', 'TWzh'),
        ('zh-CN', 'CNzh'),
        ('ja', 'JPja'),
        ('th-TH', 'THth'),
        ('sv-SE', None),
        ('', None),
        (None, None),
    ],
)
def test_locale_tags_become_game_codes(tag, code):
    assert gamelang.from_locale(tag, us_unless_british) == code


def test_english_follows_the_games_own_rule():
    assert gamelang.from_locale('en-AU', lambda region: 'EUen') == 'EUen'


def test_the_locale_comes_from_the_first_set_variable(monkeypatch):
    monkeypatch.setenv('LC_ALL', '')
    monkeypatch.setenv('LC_MESSAGES', 'C')
    monkeypatch.setenv('LANG', 'nl_NL.UTF-8')

    assert gamelang.posix_locale() == 'nl_NL'


def test_no_locale_without_one_set(monkeypatch):
    for var in ('LC_ALL', 'LC_MESSAGES', 'LANG'):
        monkeypatch.delenv(var, raising=False)

    assert gamelang.posix_locale() is None


def test_every_language_has_a_browser_locale():
    assert gamelang.LANGUAGES.keys() == gamelang.LOCALES.keys()


def test_an_ini_value_is_read_from_its_section(tmp_path):
    ini = tmp_path / 'recomp.ini'
    ini.write_text('[video]\nlang = no\n; lang = commented\n[Language]\nLang = "de-DE"  # the user\'s pick\n')

    assert gamelang.ini_value(ini, 'lang', section='language') == 'de-DE'


def test_an_ini_value_without_a_section_is_found_anywhere(tmp_path):
    ini = tmp_path / 'recomp.ini'
    ini.write_text('[general]\ntext_language = EUnl\n')

    assert gamelang.ini_value(ini, 'text_language') == 'EUnl'


def test_an_unset_ini_value_is_empty(tmp_path):
    ini = tmp_path / 'recomp.ini'
    ini.write_text('[language]\n')

    assert gamelang.ini_value(ini, 'lang', section='language') == ''


def test_no_ini_value_without_the_file(tmp_path):
    assert gamelang.ini_value(tmp_path / 'missing.ini', 'lang') is None
