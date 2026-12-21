"""The page in the app's own window, or no window (the caller then uses the browser): without pywebview, in the
packaged Linux build, or when its GUI can't open one. A made-up pywebview: no window opens."""

import sys
from types import SimpleNamespace
from typing import Any

import pytest
from fake_window import Threads

from hyrule_progress.core import appwindow
from hyrule_progress.core.appwindow import AppWindow
from hyrule_progress.core.paths import DATA
from hyrule_progress.core.windowplace import MIN_SIZE

URL = 'http://localhost:8788/'


class Event(list):
    def __iadd__(self, handler: Any) -> Event:
        self.append(handler)
        return self


class Webview:
    """pywebview: makes `made` (a window, or None), then runs until it is closed, or fails to."""

    def __init__(self, made: Any = True, fails: Exception | None = None) -> None:
        self.made = SimpleNamespace(events=SimpleNamespace(closing=Event(), shown=Event())) if made else None
        self.fails = fails
        self.settings: dict[str, Any] = {}
        self.created: list[tuple[tuple, dict[str, Any]]] = []
        self.started: list[dict[str, Any]] = []

    def create_window(self, *args: Any, **kw: Any) -> Any:
        self.created.append((args, kw))
        return self.made

    def start(self, **kw: Any) -> None:
        self.started.append(kw)
        if self.fails:
            raise self.fails


@pytest.fixture(autouse=True)
def from_source(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(appwindow, 'FROZEN', False)
    monkeypatch.setattr(appwindow, 'WINDOWS', False)


def opened(monkeypatch: pytest.MonkeyPatch, webview: Any) -> tuple[bool, AppWindow]:
    monkeypatch.setitem(sys.modules, 'webview', webview)
    ui = AppWindow(lambda url: None, Threads())
    return ui.open(URL), ui


def test_the_page_in_the_app_window_until_it_is_closed(monkeypatch: pytest.MonkeyPatch):
    webview = Webview()

    shown, ui = opened(monkeypatch, webview)

    assert shown is True
    assert (ui.window, ui.mode) == (webview.made, 'window')
    assert webview.settings == {'OPEN_EXTERNAL_LINKS_IN_BROWSER': True}
    [(args, kw)] = webview.created
    assert args == ('Hyrule Progress', URL + '?app=1')
    assert (kw['width'], kw['height'], kw['min_size']) == (1400, 900, MIN_SIZE)
    assert webview.started == [{'gui': None, 'private_mode': False, 'storage_path': str(DATA / 'webview')}]
    made: Any = webview.made
    assert (made.events.closing, made.events.shown) == ([ui.save_mini], [ui.start_menu_guard])


def test_on_windows_edges_webview(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(appwindow, 'WINDOWS', True)
    webview = Webview()

    opened(monkeypatch, webview)

    assert webview.started[0]['gui'] == 'edgechromium'


@pytest.mark.parametrize('webview', [Webview(made=False), Webview(fails=RuntimeError('no WebView2 runtime'))])
def test_a_window_that_cant_open_leaves_the_browser(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, webview: Webview
):
    shown, ui = opened(monkeypatch, webview)

    assert shown is False
    assert (ui.window, ui.mode) == (None, 'browser')
    assert caplog.records[-1].message == 'No app window: using the browser'


def test_without_pywebview_the_browser(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture):
    caplog.set_level('INFO')

    shown, _ = opened(monkeypatch, None)

    assert shown is False
    assert caplog.records[0].message.startswith('No pywebview (')


def test_a_pywebview_that_fails_to_load_is_logged(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture):
    def broken(name: str) -> Any:
        raise RuntimeError('broken install')

    monkeypatch.setattr(appwindow, 'import_module', broken)

    assert AppWindow().open(URL) is False
    assert caplog.records[0].message == 'pywebview could not load: using the browser'


def test_the_packaged_linux_build_has_no_app_window(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(appwindow, 'FROZEN', True)
    webview = Webview()

    shown, _ = opened(monkeypatch, webview)

    assert shown is False
    assert webview.created == []
