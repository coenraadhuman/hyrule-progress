"""Which display language Windows has, for Savage Wind's `auto` text language: asked of Windows itself, logged when
Windows won't say. A made-up ctypes stands in for Windows."""

import ctypes
import sys
import types

import pytest

from hyrule_progress.games.botw import gamelang


def test_the_windows_display_language_is_asked_of_windows(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gamelang.os, 'name', 'nt')
    monkeypatch.setattr(gamelang, 'windows_locale', lambda: 'it-IT')

    assert gamelang.system_locale() == 'it-IT'


def fake_windows(monkeypatch: pytest.MonkeyPatch, name_of: object) -> None:
    class Buffer:
        value = 'nl-NL'

    kernel32 = types.SimpleNamespace(GetUserDefaultUILanguage=lambda: 0x0413, LCIDToLocaleName=name_of)
    ctypes = types.SimpleNamespace(
        create_unicode_buffer=lambda size: Buffer(), windll=types.SimpleNamespace(kernel32=kernel32)
    )
    monkeypatch.setitem(sys.modules, 'ctypes', ctypes)


def test_windows_names_its_display_language(monkeypatch: pytest.MonkeyPatch):
    fake_windows(monkeypatch, lambda lcid, buf, size, flags: 6)

    assert gamelang.windows_locale() == 'nl-NL'


def test_a_language_windows_has_no_name_for_is_none(monkeypatch: pytest.MonkeyPatch):
    fake_windows(monkeypatch, lambda lcid, buf, size, flags: 0)

    assert gamelang.windows_locale() is None


def test_no_windows_display_language_elsewhere(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture):
    monkeypatch.delattr(ctypes, 'windll', raising=False)  # (as on Linux and macOS)

    assert gamelang.windows_locale() is None
    assert 'Windows did not say its display language' in caplog.text


def test_a_windows_that_wont_say_has_none(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture):
    def refuse(lcid: int, buf: object, size: int, flags: int) -> int:
        raise OSError('access denied')

    fake_windows(monkeypatch, refuse)

    assert gamelang.windows_locale() is None
    assert 'access denied' in caplog.text


def test_a_bug_in_asking_windows_is_not_hidden(monkeypatch: pytest.MonkeyPatch):
    def wrong(lcid: int, buf: object, size: int, flags: int) -> int:
        raise TypeError('wrong argument')

    fake_windows(monkeypatch, wrong)

    with pytest.raises(TypeError):
        gamelang.windows_locale()
