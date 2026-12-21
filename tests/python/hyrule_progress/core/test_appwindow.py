"""The page's window: the app's own (pywebview) or the browser; the app window turned into the mini map and back.
A made-up pywebview window, screens and threads (fake_window.py): no window opens."""

from types import SimpleNamespace

import pytest
from fake_window import Shown, Threads, Window

from hyrule_progress.core import appwindow
from hyrule_progress.core.appwindow import AppWindow
from hyrule_progress.core.windowplace import MIN_SIZE, MINI_MIN

SCREEN = (0, 0, 1920, 1040)
CORNER = (1920 - 360 - 16, 1040 - 360 - 16, 360, 360)


@pytest.fixture(autouse=True)
def one_screen(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(appwindow, 'work_areas', lambda window: [SCREEN])
    monkeypatch.setattr(appwindow, 'WINDOWS', False)


def app_window(window: Window | None = None) -> tuple[AppWindow, list[str], Threads]:
    opened: list[str] = []
    threads = Threads()
    ui = AppWindow(opened.append, threads)
    ui.window, ui.url, ui.mode = window, 'http://localhost:8788/', 'window' if window else 'browser'
    return ui, opened, threads


def test_in_the_browser_focus_opens_the_page_again():
    ui, opened, _ = app_window()

    ui.focus()
    ui.open_browser()

    assert opened == ['http://localhost:8788/'] * 2


def test_nothing_to_open_before_the_app_has_an_address():
    ui, opened, _ = app_window()
    ui.url = ''

    ui.focus()

    assert opened == []


def test_the_app_window_comes_to_the_front():
    window = Window()
    ui, _, _ = app_window(window)

    ui.focus()

    assert (window.asked, window.on_top) == (['restore', 'show'], False)


def test_a_window_that_wont_come_to_the_front_is_logged(caplog: pytest.LogCaptureFixture):
    ui, _, _ = app_window(Window(broken=True))

    ui.focus()

    assert caplog.records[0].message == 'The window could not come to the front'


def test_the_mini_map_in_the_corner_on_top_and_back():
    window = Window()
    ui, _, _ = app_window(window)
    state = Shown()

    mini = ui.set_view('mini', state)
    at_mini = (window.x, window.y, window.width, window.height, window.on_top, window.min_size)
    ui.focus()
    normal = ui.set_view('normal', state)

    assert (mini, normal) == ('mini', 'normal')
    assert at_mini == (*CORNER, True, MINI_MIN)
    assert (window.x, window.y, window.width, window.height, window.on_top) == (100, 50, 1200, 800, False)
    assert window.min_size == MIN_SIZE
    assert state.settings['ui']['mini'] == dict(zip('xywh', CORNER, strict=True))


def test_the_mini_map_goes_back_where_it_was_kept():
    window = Window()
    ui, _, _ = app_window(window)

    ui.set_view('mini', Shown({'x': 500, 'y': 400, 'w': 300, 'h': 280}))

    assert (window.x, window.y, window.width, window.height) == (500, 400, 300, 280)


def test_a_maximized_window_is_restored_for_the_mini_map_and_maximized_again():
    window = Window(native=SimpleNamespace(WindowState='Maximized'))
    ui, _, _ = app_window(window)

    ui.set_view('mini', Shown())
    ui.set_view('normal', Shown())

    assert window.asked == ['restore', 'maximize']


def test_asking_for_the_view_it_has_changes_nothing():
    window = Window()
    ui, _, _ = app_window(window)

    assert ui.set_view('normal', Shown()) == 'normal'
    assert (window.x, window.width, window.asked) == (100, 1200, [])


def test_a_normal_window_never_seen_gets_the_usual_size():
    window = Window()
    ui, _, _ = app_window(window)
    ui.view = 'mini'
    window.width, window.height = 300, 300

    ui.set_view('normal', Shown())

    assert (window.x, window.width, window.height) == (100, 1400, 900)


@pytest.mark.parametrize(('window', 'view', 'error'), [(None, 'mini', 'only in the app window'),
                                                       (Window(), 'tiny', 'mode must be mini or normal')])  # fmt: skip
def test_the_mini_map_only_in_the_app_window(window: Window | None, view: str, error: str):
    ui, _, _ = app_window(window)

    with pytest.raises(ValueError, match=error):
        ui.set_view(view, Shown())


def test_the_mini_maps_place_is_kept_when_the_window_closes(caplog: pytest.LogCaptureFixture):
    ui, _, _ = app_window(Window())
    state = Shown()
    ui.state = state
    ui.save_mini()  # (not the mini map: nothing to keep)
    ui.set_view('mini', state)

    ui.save_mini()
    state.save = lambda: (_ for _ in ()).throw(OSError('disk full'))
    ui.save_mini()

    assert state.saved == 1
    assert caplog.records[0].message == "The mini map's place could not be kept"


def test_quitting_closes_the_window_or_stops_the_server():
    window = Window()
    ui, _, threads = app_window(window)
    browser, _, _ = app_window()
    browser.server = SimpleNamespace(stopped=False, stop=lambda: setattr(browser.server, 'stopped', True))

    ui.quit_soon()
    [(delay, quit)] = threads.work
    quit()
    browser.quit()

    assert (delay, window.asked, browser.server.stopped) == (appwindow.QUIT_DELAY_S, ['destroy'], True)


def test_on_windows_the_menu_guard_watches_the_window(monkeypatch: pytest.MonkeyPatch):
    guarded: list[int] = []
    monkeypatch.setattr(appwindow, 'WINDOWS', True)
    monkeypatch.setattr(appwindow, 'guard', guarded.append)
    handle = SimpleNamespace(ToInt64=lambda: 42)
    ui, _, threads = app_window(Window(native=SimpleNamespace(Handle=handle)))

    ui.start_menu_guard()
    [(_, work)] = threads.work
    work()

    assert guarded == [42]


def test_no_menu_guard_elsewhere_or_without_a_winforms_window(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    ui, _, threads = app_window(Window())
    ui.start_menu_guard()
    monkeypatch.setattr(appwindow, 'WINDOWS', True)

    ui.start_menu_guard()

    assert threads.work == []
    assert caplog.records[0].message == 'No menu guard: not a WinForms window'


def test_the_real_browser_and_threads():
    ui = AppWindow()

    assert (ui.browse, type(ui.threads).__name__) == (appwindow.webbrowser.open, 'Threads')
