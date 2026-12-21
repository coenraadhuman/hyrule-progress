"""Windows: an Alt tap that reaches the app window (Alt alone, or a tool that taps Alt to bring the game forward) puts
the WinForms form in Windows' system-menu mode, the invisible menu of a window without a menu bar. That mode holds
the mouse capture, and the WebView2 windows inside share this thread's input state, so the whole page stops (no
timers, no /api/live: the mini map freezes over the game) until a click or another Alt ends it. On a window that
isn't in front it never ends by itself, so a thread cancels it there. Alt+Space and the title bar's menu still work
while the window is the active one."""

import ctypes
import time
from ctypes import wintypes as W

GUARD_S = 0.25  # how often the window is looked at
GUI_INMENUMODE = 0x4  # GUITHREADINFO.flags: the thread is in menu mode
GA_ROOT = 2  # GetAncestor: the top-level window
WM_CANCELMODE = 0x1F


class GUITHREADINFO(ctypes.Structure):
    _fields_ = (
        ('cbSize', W.DWORD),
        ('flags', W.DWORD),
        ('hwndActive', W.HWND),
        ('hwndFocus', W.HWND),
        ('hwndCapture', W.HWND),
        ('hwndMenuOwner', W.HWND),
        ('hwndMoveSize', W.HWND),
        ('hwndCaret', W.HWND),
        ('rcCaret', W.RECT),
    )


def user32():
    """Windows' user32, its functions typed for 64-bit window handles."""
    dll = ctypes.WinDLL('user32')
    dll.GetWindowThreadProcessId.argtypes = (W.HWND, ctypes.c_void_p)
    dll.GetGUIThreadInfo.argtypes = (W.DWORD, ctypes.POINTER(GUITHREADINFO))
    dll.GetAncestor.argtypes = (W.HWND, W.UINT)
    dll.GetAncestor.restype = W.HWND
    dll.GetForegroundWindow.restype = W.HWND
    dll.IsWindow.argtypes = (W.HWND,)
    dll.PostMessageW.argtypes = (W.HWND, W.UINT, W.WPARAM, W.LPARAM)
    return dll


class MenuGuard:
    """Watches one window (hwnd) through user32 (Windows' own, or a made-up one), sleeping between looks."""

    def __init__(self, hwnd, user32, sleep=time.sleep):
        self.hwnd = hwnd
        self.user32 = user32
        self.sleep = sleep

    def run(self) -> None:
        """Until the window is gone."""
        tid = self.user32.GetWindowThreadProcessId(self.hwnd, None)
        info = GUITHREADINFO(cbSize=ctypes.sizeof(GUITHREADINFO))
        while self.user32.IsWindow(self.hwnd):
            self._look(tid, info)
            self.sleep(GUARD_S)

    def _look(self, tid, info) -> None:
        u = self.user32
        if not (u.GetGUIThreadInfo(tid, ctypes.byref(info)) and info.flags & GUI_INMENUMODE):
            return
        front = u.GetForegroundWindow()
        if not front or u.GetAncestor(front, GA_ROOT) != self.hwnd:
            u.PostMessageW(info.hwndMenuOwner or self.hwnd, WM_CANCELMODE, 0, 0)


def guard(hwnd) -> None:
    """The guard thread's work, for the app window's handle."""
    MenuGuard(hwnd, user32()).run()
