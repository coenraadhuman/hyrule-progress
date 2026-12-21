"""Where the mini map goes: back where it was while that is still on a screen, else in the bottom right corner of
the screen the window is on. The screens come from WinForms on Windows and from pywebview elsewhere, both made up."""

import sys
from types import SimpleNamespace
from typing import Any

import pytest

from hyrule_progress.core import windowplace
from hyrule_progress.core.windowplace import (
    FALLBACK_AREA,
    MINI_MIN,
    area_at,
    maximized,
    mini_rect,
    set_min_size,
    work_areas,
)

LEFT, RIGHT = (0, 0, 1920, 1040), (1920, 0, 2560, 1400)


def test_the_mini_map_goes_back_where_it_was():
    assert mini_rect({'x': 2000, 'y': 100, 'w': 400, 'h': 300}, [LEFT, RIGHT], None) == (2000, 100, 400, 300)


def test_never_smaller_than_its_buttons_need():
    assert mini_rect({'x': 10, 'y': 10, 'w': 50, 'h': 50}, [LEFT], None) == (10, 10, *MINI_MIN)


@pytest.mark.parametrize(
    'saved',
    [
        {'x': 5000, 'y': 100, 'w': 400, 'h': 300},  # on a screen that is gone
        {'x': 100, 'y': -20, 'w': 400, 'h': 300},  # its title bar above the top
        {'x': 100, 'y': 100, 'w': 400},
        {'x': 100, 'y': 100, 'w': 400, 'h': '300'},
        None,
    ],
)
def test_otherwise_the_bottom_right_corner_of_the_windows_screen(saved: Any):
    assert mini_rect(saved, [LEFT, RIGHT], (3000, 500)) == (1920 + 2560 - 360 - 16, 1400 - 360 - 16, 360, 360)


def test_a_window_on_no_screen_gets_the_first_and_a_small_screen_a_smaller_map():
    small = (0, 0, 300, 200)

    assert area_at([LEFT, RIGHT], (9000, 9000)) == LEFT
    assert area_at([LEFT, RIGHT], None) == LEFT
    assert mini_rect(None, [small], None) == (-16, -16, 300, 200)


def screen(x: int, y: int, w: int, h: int) -> Any:
    return SimpleNamespace(x=x, y=y, width=w, height=h, WorkingArea=SimpleNamespace(X=x, Y=y, Width=w, Height=h))


@pytest.fixture
def dotnet(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """The .NET namespaces pywebview's WinForms window gives Python on Windows, made up."""
    net = SimpleNamespace(
        Screen=SimpleNamespace(AllScreens=[screen(0, 0, 3840, 2080)]),
        Size=lambda w, h: (w, h),
        Action=lambda f: f,
    )
    for name in ('System', 'System.Windows', 'System.Windows.Forms', 'System.Drawing'):
        monkeypatch.setitem(sys.modules, name, net)
    monkeypatch.setattr(windowplace, 'WINDOWS', True)
    return net


class Form:
    """pywebview's WinForms form (window.native), at 200 %."""

    _scale = 2
    MinimumSize = None
    WindowState = 'Normal'

    def __init__(self, invoke: bool = False) -> None:
        self.InvokeRequired = invoke
        self.invoked = 0

    def Invoke(self, action: Any) -> None:
        self.invoked += 1
        action()


def test_on_windows_the_screens_usable_part_scaled_like_the_window(dotnet: SimpleNamespace):
    assert work_areas(SimpleNamespace(native=Form())) == [(0, 0, 1920, 1040)]


def test_elsewhere_pywebviews_screens_less_room_for_a_panel(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setitem(sys.modules, 'webview', SimpleNamespace(screens=[screen(0, 0, 1920, 1080)]))

    assert work_areas(SimpleNamespace()) == [(0, 0, 1920, 1080 - 48)]


def test_screens_that_cant_be_read_give_one_of_a_usual_size(
    monkeypatch: pytest.MonkeyPatch, dotnet: SimpleNamespace, caplog: pytest.LogCaptureFixture
):
    dotnet.Screen = None
    monkeypatch.setitem(sys.modules, 'webview', None)

    assert work_areas(SimpleNamespace(native=Form())) == [FALLBACK_AREA]
    assert [r.message for r in caplog.records] == ['No screen sizes from Windows', 'No screen sizes from pywebview']


@pytest.mark.parametrize('other_thread', [True, False])
def test_the_smallest_size_on_windows_goes_to_the_form_on_its_own_thread(dotnet: SimpleNamespace, other_thread: bool):
    form = Form(invoke=other_thread)
    window = SimpleNamespace(native=form)

    set_min_size(window, (240, 240))

    assert (window.min_size, form.MinimumSize, form.invoked) == ((240, 240), (480, 480), int(other_thread))


def test_a_form_that_wont_take_a_smallest_size_is_logged(dotnet: SimpleNamespace, caplog: pytest.LogCaptureFixture):
    del dotnet.Size
    form = Form()

    set_min_size(SimpleNamespace(native=form), (240, 240))

    assert form.MinimumSize is None
    assert caplog.records[0].message == 'The window keeps its smallest size'


def test_elsewhere_only_pywebview_hears_of_the_smallest_size(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(windowplace, 'WINDOWS', False)
    form = Form()
    window = SimpleNamespace(native=form)

    set_min_size(window, (240, 240))

    assert (window.min_size, form.MinimumSize) == ((240, 240), None)


def test_only_a_winforms_window_says_it_is_maximized():
    form = Form()
    form.WindowState = 'Maximized'

    assert maximized(SimpleNamespace(native=form))
    assert not maximized(SimpleNamespace(native=Form()))
    assert not maximized(SimpleNamespace())


def test_a_bug_in_asking_the_window_is_not_hidden():
    class Broken:
        @property
        def WindowState(self) -> str:
            raise RuntimeError('window gone')

    with pytest.raises(RuntimeError):
        maximized(SimpleNamespace(native=Broken()))
