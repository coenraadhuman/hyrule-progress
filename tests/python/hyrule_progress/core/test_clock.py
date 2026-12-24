import sys
import types

import pytest

from hyrule_progress.core import clock

POSIX_VARS = ('LC_ALL', 'LC_TIME', 'LANG')


@pytest.fixture(autouse=True)
def not_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clock.os, 'name', 'posix')
    for var in POSIX_VARS:
        monkeypatch.delenv(var, raising=False)


def test_dates_follow_the_computers_date_format_not_its_language(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv('LANG', 'en_US.UTF-8')
    monkeypatch.setenv('LC_TIME', 'en_GB.UTF-8')

    assert clock.clock_locale() == 'en-GB'


def test_lc_all_overrides_the_date_format(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv('LC_TIME', 'en_GB.UTF-8')
    monkeypatch.setenv('LC_ALL', 'nl_NL.UTF-8')

    assert clock.clock_locale() == 'nl-NL'


def test_a_computer_without_a_format_leaves_it_to_the_browser(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv('LANG', 'C.UTF-8')

    assert clock.clock_locale() is None


@pytest.mark.parametrize('tag', ['sr_RS@latin', 'de_DE.ISO-8859-1@euro'])
def test_the_encoding_and_variant_are_left_off(monkeypatch: pytest.MonkeyPatch, tag: str):
    monkeypatch.setenv('LANG', tag)

    assert clock.clock_locale() in ('sr-RS', 'de-DE')


def test_a_name_a_browser_could_not_read_is_not_sent(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv('LANG', 'english_united-states')

    assert clock.clock_locale() is None


def test_on_windows_its_own_regional_format_is_asked(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(clock.os, 'name', 'nt')
    monkeypatch.setattr(clock, 'windows_locale', lambda: 'en-ZA')

    assert clock.clock_locale() == 'en-ZA'


def test_windows_says_its_regional_format(monkeypatch: pytest.MonkeyPatch):
    buf = types.SimpleNamespace(value='en-ZA')
    kernel32 = types.SimpleNamespace(GetUserDefaultLocaleName=lambda b, size: 6)
    ctypes = types.SimpleNamespace(
        create_unicode_buffer=lambda size: buf, windll=types.SimpleNamespace(kernel32=kernel32)
    )
    monkeypatch.setitem(sys.modules, 'ctypes', ctypes)

    assert clock.windows_locale() == 'en-ZA'


def test_a_windows_that_wont_say_has_no_format(monkeypatch: pytest.MonkeyPatch):
    kernel32 = types.SimpleNamespace(GetUserDefaultLocaleName=lambda b, size: 0)
    ctypes = types.SimpleNamespace(
        create_unicode_buffer=lambda size: None, windll=types.SimpleNamespace(kernel32=kernel32)
    )
    monkeypatch.setitem(sys.modules, 'ctypes', ctypes)

    assert clock.windows_locale() is None
