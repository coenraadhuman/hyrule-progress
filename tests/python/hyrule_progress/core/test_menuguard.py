"""Windows: the window's invisible system menu, left on by an Alt tap while another window (the game) is in front,
is cancelled so the page keeps running. A made-up user32: no window, no waiting."""

import ctypes
from ctypes import wintypes
from typing import Any

import pytest

from hyrule_progress.core import menuguard
from hyrule_progress.core.menuguard import GUI_INMENUMODE, WM_CANCELMODE, MenuGuard

HWND, GAME, MENU, CHILD = 100, 200, 300, 101


class User32:
    """The window lives for `checks` looks; in menu mode (with its menu owner) while `in_menu`; `front` in front."""

    def __init__(self, checks: int, in_menu: bool, front: int | None) -> None:
        self.checks = checks
        self.in_menu = in_menu
        self.front = front
        self.posted: list[tuple[int, int]] = []

    def GetWindowThreadProcessId(self, hwnd: int, pid: Any) -> int:
        return 7

    def IsWindow(self, hwnd: int) -> bool:
        self.checks -= 1
        return self.checks >= 0

    def GetGUIThreadInfo(self, tid: int, ref: Any) -> bool:
        info = ref._obj
        info.flags = GUI_INMENUMODE if self.in_menu else 0
        info.hwndMenuOwner = MENU
        return tid == 7

    def GetForegroundWindow(self) -> int | None:
        return self.front

    def GetAncestor(self, hwnd: int, flags: int) -> int:
        return HWND if hwnd == CHILD else hwnd

    def PostMessageW(self, hwnd: int, msg: int, wparam: int, lparam: int) -> None:
        self.posted.append((hwnd, msg))


def guard(user32: User32) -> list[float]:
    sleeps: list[float] = []
    MenuGuard(HWND, user32, sleeps.append).run()
    return sleeps


@pytest.mark.parametrize('front', [GAME, None])
def test_the_menu_is_cancelled_while_another_window_is_in_front(front: int | None):
    user32 = User32(checks=2, in_menu=True, front=front)

    sleeps = guard(user32)

    assert user32.posted == [(MENU, WM_CANCELMODE)] * 2
    assert sleeps == [menuguard.GUARD_S] * 2


@pytest.mark.parametrize(('in_menu', 'front'), [(True, HWND), (True, CHILD), (False, GAME)])
def test_alone_while_the_window_is_in_front_or_no_menu_is_on(in_menu: bool, front: int):
    user32 = User32(checks=3, in_menu=in_menu, front=front)

    guard(user32)

    assert user32.posted == []


def test_windows_own_user32(monkeypatch: pytest.MonkeyPatch):
    class Dll:
        def __init__(self, name: str) -> None:
            self.name = name
            for f in ('GetWindowThreadProcessId', 'GetGUIThreadInfo', 'GetAncestor', 'GetForegroundWindow',
                      'IsWindow', 'PostMessageW'):  # fmt: skip
                setattr(self, f, type('Function', (), {})())

    monkeypatch.setattr(ctypes, 'WinDLL', Dll, raising=False)

    dll: Any = menuguard.user32()

    assert dll.name == 'user32'
    assert dll.GetAncestor.restype is wintypes.HWND


def test_the_guard_watches_until_the_window_is_gone(monkeypatch: pytest.MonkeyPatch):
    user32 = User32(checks=1, in_menu=True, front=GAME)
    monkeypatch.setattr(menuguard, 'user32', lambda: user32)
    monkeypatch.setattr(menuguard.time, 'sleep', lambda s: None)

    menuguard.guard(HWND)

    assert user32.posted == [(MENU, WM_CANCELMODE)]
