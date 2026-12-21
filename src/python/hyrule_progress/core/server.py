"""Hyrule Progress: a local web app showing your Zelda progress (Breath of the Wild, Tears of the Kingdom) from your
saves, on a map built from your own game files.

    HyruleProgress.exe (Windows), HyruleProgress-linux-<arch>.AppImage or ./HyruleProgress-linux-x86_64 (Linux),
    Hyrule Progress.app (macOS)
    (or from source: uv run hyrule-progress [--save-dir DIR] [--port 8788] [--no-browser])

On first start the page shows a setup screen: pick the PC port's folder (found automatically when possible), then
it draws the map and builds the collectibles and quest list from your own game files. Each game is a Game
(core/game.py) in games/<id>/; the server only knows them through it.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any

from . import oldapps, prefs
from .api import Services, make_app
from .api.files import static_folders
from .api.guard import CSRF_HEADER
from .changes import FolderWatch
from .config import move_old_data
from .embedded import EmbeddedServer
from .lan import Lan
from .paths import (
    APP_ID,
    APP_NAME,
    DATA,
    FROZEN,
    LOG,
    OLD_APPS,
    PORTABLE,
    PORTABLE_NOTE,
    VERSION,
    WINDOWS,
)
from .state import State
from .updates import Updates

QUIT_DELAY_S = 0.3  # quitting from the page waits this long, so the page gets its answer first


class Ui:
    """How the page is shown: in the app's own window (pywebview: Edge WebView2 on Windows, GTK or Qt on
    Linux when running from source) or in the browser (always, in the packaged Linux build)."""

    mode = 'browser'
    window: Any = None  # the pywebview window, once there is one
    url = ''  # the app's own address, set at start
    server: Any = None  # the app's EmbeddedServer, set at start

    @classmethod
    def focus(cls):
        """Bring the window to the front (a second launch of the exe asks for this)."""
        w = cls.window
        if not w:
            if cls.url:
                webbrowser.open(cls.url)
            return
        try:
            w.restore()
            w.show()
            w.on_top = True
            w.on_top = cls.view == 'mini'  # the mini map stays on top
        except Exception:
            traceback.print_exc()

    # Mini map (/api/window): a small window in a corner of the screen that stays on top of the game, with only
    # the map following Link. The normal window keeps its size and place to go back to; the mini one's are kept
    # in the ui prefs (key 'mini', written here, never by the page) for next time.
    MIN_SIZE = (760, 520)  # the normal window: side panel and map
    MINI_SIZE = (360, 360)
    MINI_MIN = (240, 240)  # below this the zoom buttons and the way back no longer fit
    MINI_MARGIN = 16
    view = 'normal'
    normal = None  # (x, y, width, height, maximized) before going mini
    state = None

    @classmethod
    def set_view(cls, view, state):
        w = cls.window
        if not w:
            raise ValueError('only in the app window')
        if view not in ('mini', 'normal'):
            raise ValueError('mode must be mini or normal')
        cls.state = state
        if view == cls.view:
            return view
        if view == 'mini':
            maxed = cls._maximized()
            if maxed:
                w.restore()
            cls.normal = (w.x, w.y, w.width, w.height, maxed)
            x, y, width, height = cls._mini_rect((state.settings.get('ui') or {}).get('mini'))
            cls._set_min_size(cls.MINI_MIN)
            w.resize(width, height)
            w.move(x, y)
            w.on_top = True
        else:
            cls.save_mini()
            w.on_top = False
            cls._set_min_size(cls.MIN_SIZE)
            x, y, width, height, maxed = cls.normal or (None, None, 1400, 900, False)
            w.resize(max(width, cls.MIN_SIZE[0]), max(height, cls.MIN_SIZE[1]))
            if x is not None:
                w.move(x, y)
            if maxed:
                w.maximize()
        cls.view = view
        return view

    @classmethod
    def save_mini(cls):
        """Keep where the mini window is now (the user may have moved or resized it) for next time."""
        if cls.view != 'mini' or not (cls.window and cls.state):
            return
        try:
            w = cls.window
            prefs.keep_one(cls.state, 'mini', {'x': w.x, 'y': w.y, 'w': w.width, 'h': w.height})
        except Exception:
            traceback.print_exc()

    @classmethod
    def _mini_rect(cls, saved):
        """The kept mini window while it's still on a screen (a monitor may be gone since), else the default size
        in the bottom right corner of the screen the window is on, above the taskbar."""
        areas = cls._work_areas()
        if isinstance(saved, dict) and all(isinstance(saved.get(k), int) for k in ('x', 'y', 'w', 'h')):
            x, y = saved['x'], saved['y']
            width, height = max(saved['w'], cls.MINI_MIN[0]), max(saved['h'], cls.MINI_MIN[1])
            # its title bar must be on a screen, so it can still be dragged
            if any(ax <= x + width // 2 < ax + aw and ay <= y + 10 < ay + ah for ax, ay, aw, ah in areas):
                return x, y, width, height
        ax, ay, aw, ah = cls._area_of_window(areas)
        width, height = min(cls.MINI_SIZE[0], aw), min(cls.MINI_SIZE[1], ah)
        return ax + aw - width - cls.MINI_MARGIN, ay + ah - height - cls.MINI_MARGIN, width, height

    @classmethod
    def _area_of_window(cls, areas):
        w = cls.window
        try:
            cx, cy = w.x + w.width // 2, w.y + w.height // 2
            for a in areas:
                if a[0] <= cx < a[0] + a[2] and a[1] <= cy < a[1] + a[3]:
                    return a
        except Exception:
            traceback.print_exc()
        return areas[0]

    @classmethod
    def _work_areas(cls):
        """Each screen's usable part (without the taskbar), in the units of window.move and window.x. Windows:
        WinForms' Screen.WorkingArea (pywebview's window is a WinForms form; scaled like pywebview's own move);
        elsewhere pywebview's screens, less room for a panel at the bottom."""
        form = getattr(cls.window, 'native', None)
        if WINDOWS and form is not None:
            try:
                from System.Windows.Forms import Screen

                k = form._scale or 1
                return [
                    (int(a.X / k), int(a.Y / k), int(a.Width / k), int(a.Height / k))
                    for a in (sc.WorkingArea for sc in Screen.AllScreens)
                ]
            except Exception:
                traceback.print_exc()
        try:
            import webview

            areas = [(sc.x, sc.y, sc.width, sc.height - 48) for sc in webview.screens]
            if areas:
                return areas
        except Exception:
            traceback.print_exc()
        return [(0, 0, 1280, 720)]

    @classmethod
    def _maximized(cls):
        try:
            return str(cls.window.native.WindowState) == 'Maximized'
        except AttributeError:  # not a WinForms window (GTK or Qt, from source): never asked to stay maximized
            return False

    @classmethod
    def _set_min_size(cls, size):
        """pywebview has no call to change the smallest size once the window is open, and the normal one's is
        too big for the mini map. On Windows its WinForms form (window.native) has it; elsewhere (GTK or Qt, from
        source) the mini window can't get smaller than the normal one's minimum."""
        w = cls.window
        w.min_size = size
        form = getattr(w, 'native', None)
        if not (WINDOWS and form is not None):
            return
        try:
            from System import Action
            from System.Drawing import Size

            def apply():
                k = form._scale or 1
                form.MinimumSize = Size(int(size[0] * k), int(size[1] * k))

            if form.InvokeRequired:
                form.Invoke(Action(apply))
            else:
                apply()
        except Exception:
            traceback.print_exc()

    # An Alt tap that reaches the window (Alt alone, or a tool that taps Alt to bring the game forward) puts the
    # WinForms form in Windows' system-menu mode, the invisible menu of a window without a menu bar. That mode holds
    # the mouse capture, and the WebView2 windows inside share this thread's input state, so the whole page stops
    # (no timers, no /api/live: the mini map freezes over the game) until a click or another Alt ends it. On a window
    # that isn't in front it never ends by itself, so a thread cancels it there. Alt+Space and the title bar's menu
    # still work while the window is the active one.
    MENU_GUARD_S = 0.25

    @classmethod
    def start_menu_guard(cls):
        if not WINDOWS:
            return
        try:
            hwnd = cls.window.native.Handle.ToInt64()
        except Exception:
            traceback.print_exc()
            return
        threading.Thread(target=cls._menu_guard, args=(hwnd,), name='menu-guard', daemon=True).start()

    @classmethod
    def _menu_guard(cls, hwnd):
        import ctypes
        from ctypes import wintypes as W

        class GUITHREADINFO(ctypes.Structure):
            _fields_ = [
                ('cbSize', W.DWORD),
                ('flags', W.DWORD),
                ('hwndActive', W.HWND),
                ('hwndFocus', W.HWND),
                ('hwndCapture', W.HWND),
                ('hwndMenuOwner', W.HWND),
                ('hwndMoveSize', W.HWND),
                ('hwndCaret', W.HWND),
                ('rcCaret', W.RECT),
            ]

        GUI_INMENUMODE, GA_ROOT, WM_CANCELMODE = 0x4, 2, 0x1F
        user32 = ctypes.WinDLL('user32')
        user32.GetWindowThreadProcessId.argtypes = (W.HWND, ctypes.c_void_p)
        user32.GetGUIThreadInfo.argtypes = (W.DWORD, ctypes.POINTER(GUITHREADINFO))
        user32.GetAncestor.argtypes = (W.HWND, W.UINT)
        user32.GetAncestor.restype = W.HWND
        user32.GetForegroundWindow.restype = W.HWND
        user32.IsWindow.argtypes = (W.HWND,)
        user32.PostMessageW.argtypes = (W.HWND, W.UINT, W.WPARAM, W.LPARAM)
        tid = user32.GetWindowThreadProcessId(hwnd, None)
        info = GUITHREADINFO(cbSize=ctypes.sizeof(GUITHREADINFO))
        while user32.IsWindow(hwnd):
            if user32.GetGUIThreadInfo(tid, ctypes.byref(info)) and info.flags & GUI_INMENUMODE:
                fg = user32.GetForegroundWindow()
                if not fg or user32.GetAncestor(fg, GA_ROOT) != hwnd:
                    user32.PostMessageW(info.hwndMenuOwner or hwnd, WM_CANCELMODE, 0, 0)
            time.sleep(cls.MENU_GUARD_S)

    @classmethod
    def quit(cls):
        if cls.window:
            cls.window.destroy()  # ends webview.start(); main() then stops the server
        else:
            cls.server.stop()

    @classmethod
    def open_browser(cls):
        webbrowser.open(cls.url)

    @classmethod
    def quit_soon(cls):
        """Quit from the page: on a thread of its own, after the answer has gone out."""
        threading.Timer(QUIT_DELAY_S, cls.quit).start()


# ---------------------------------------------------------------- state


# ---------------------------------------------------------------- folder picker

_dialog_lock = threading.Lock()


def _desktop_folder_dialog(start, title, directory=True):
    """Linux: the desktop's own folder (or file) picker through zenity (GNOME and most others) or kdialog (KDE,
    Steam Deck). Returns (shown, path): shown is False when neither could open a window."""
    if directory:
        tools = [
            ['zenity', '--file-selection', '--directory', f'--title={title}', f'--filename={start.rstrip("/")}/'],
            ['kdialog', '--title', title, '--getexistingdirectory', start],
        ]
    else:
        tools = [
            ['zenity', '--file-selection', f'--title={title}', f'--filename={start.rstrip("/")}/'],
            ['kdialog', '--title', title, '--getopenfilename', start],
        ]
    if 'KDE' in os.environ.get('XDG_CURRENT_DESKTOP', '').upper():
        tools.reverse()
    for cmd in tools:
        if not shutil.which(cmd[0]):
            continue
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        except OSError, subprocess.TimeoutExpired:
            continue
        if r.returncode == 0:
            return True, r.stdout.strip() or None
        if r.returncode == 1 and not r.stderr.strip():  # cancelled
            return True, None
        print(f'{cmd[0]} failed ({r.returncode}): {r.stderr.strip()[:200]}')
    return False, None


def pick_folder(initial=None, exe='the game'):
    """Open the system's folder picker (on Windows on top of everything). Returns a path or None."""
    start = initial or str(Path.home())
    title = f'Select the game folder (the one with {exe})'
    with _dialog_lock:
        if not WINDOWS:
            shown, chosen = _desktop_folder_dialog(start, title)
            if shown:
                return chosen
        try:
            import tkinter
            from tkinter import filedialog

            root = tkinter.Tk()
        except Exception as e:  # no Tk in this Python, or no display
            if WINDOWS:
                raise
            print(f'No folder window: {e}')
            raise ValueError(
                'Could not open a folder window here. Install zenity or kdialog, or type the folder in.'
            ) from e
        root.withdraw()
        root.attributes('-topmost', True)
        try:
            chosen = filedialog.askdirectory(parent=root, mustexist=True, initialdir=start, title=title)
        finally:
            root.destroy()
        return chosen or None


def pick_game_file(initial=None, exe='savagewind'):
    """The system's file picker for the game: savagewind.exe, or on Windows a .cmd/.bat that starts it (a dev build
    that needs its own PATH, say). Returns a path or None."""
    start = initial or str(Path.home())
    title = f'Select {exe}' + (' or the .cmd you start it with' if WINDOWS else ' or its AppImage')
    with _dialog_lock:
        if not WINDOWS:
            shown, chosen = _desktop_folder_dialog(start, title, directory=False)
            if shown:
                return chosen
        try:
            import tkinter
            from tkinter import filedialog

            root = tkinter.Tk()
        except Exception as e:
            if WINDOWS:
                raise
            raise ValueError(f'Could not open a file window here ({e}). Install zenity or kdialog.') from e
        root.withdraw()
        root.attributes('-topmost', True)
        kinds = (
            [('Savage Wind', 'savagewind.exe *.cmd *.bat'), ('All files', '*.*')]
            if WINDOWS
            else [('Savage Wind', 'savagewind *.AppImage'), ('All files', '*')]
        )
        try:
            chosen = filedialog.askopenfilename(parent=root, initialdir=start, title=title, filetypes=kinds)
        finally:
            root.destroy()
        return chosen or None


# ---------------------------------------------------------------- starting the game with the live map

LAUNCHERS = ('.cmd', '.bat') if WINDOWS else ('.appimage',)  # (Linux releases are an AppImage)


def game_file_ok(path, names=('savagewind.exe', 'savagewind')):
    """Only Savage Wind's own binary, a .cmd/.bat launcher (Windows) or its AppImage (Linux), picked in the file
    window. An AppImage must be executable (chmod +x), as for starting it by hand."""
    p = Path(path)
    if not p.is_file():
        return False
    if not WINDOWS and p.suffix.lower() == '.appimage':
        return 'savage' in p.name.lower() and os.access(p, os.X_OK)
    return p.name.lower() in names or p.suffix.lower() in LAUNCHERS


def game_process_running():
    """Is a Savage Wind already running (with or without its control port)?"""
    try:
        if WINDOWS:
            r = subprocess.run(
                ['tasklist', '/FI', 'IMAGENAME eq savagewind.exe', '/NH', '/FO', 'CSV'],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
            return 'savagewind.exe' in r.stdout.lower()
        r = subprocess.run(['pgrep', '-x', 'savagewind'], capture_output=True, timeout=5)
        return r.returncode == 0
    except OSError, subprocess.TimeoutExpired:
        return False


APPIMAGE_VARS = ('APPIMAGE', 'APPDIR', 'ARGV0', 'OWD')  # set by the AppImage runtime for the app it runs


def unbundled_env(env, bundle):
    """`env` for a program the packaged app starts, without the app's own unpacked folder (`bundle`, PyInstaller's
    _MEIPASS) in its library search path: a game that loads DLLs or .so files from there keeps them open, so the app
    can't remove the folder when it closes ("Failed to remove temporary directory"), or runs with the wrong library.
    On Linux, PyInstaller keeps the path from before it started as LD_LIBRARY_PATH_ORIG. Run from an AppImage, the
    variables its runtime sets about this app (APPIMAGE, APPDIR...) are left out too, so the game doesn't take them
    for its own (Savage Wind's AppImage updates itself)."""
    env = {k: v for k, v in env.items() if k not in APPIMAGE_VARS}
    if not bundle:
        return env

    def same(d):
        return os.path.normcase(os.path.abspath(d)) == os.path.normcase(os.path.abspath(bundle))

    env['PATH'] = os.pathsep.join(d for d in env.get('PATH', '').split(os.pathsep) if d and not same(d))
    if 'LD_LIBRARY_PATH_ORIG' in env:
        env['LD_LIBRARY_PATH'] = env.pop('LD_LIBRARY_PATH_ORIG')
    elif 'LD_LIBRARY_PATH' in env:
        rest = [d for d in env['LD_LIBRARY_PATH'].split(os.pathsep) if d and not same(d)]
        if rest:
            env['LD_LIBRARY_PATH'] = os.pathsep.join(rest)
        else:
            del env['LD_LIBRARY_PATH']
    return env


class _NoBundleDllDirectory:
    """While starting a program on Windows: the packaged app's DLL directory (PyInstaller sets it to the bundle with
    SetDllDirectory, and child processes inherit it) is cleared, then set back."""

    def __init__(self, bundle):
        self.bundle = bundle if WINDOWS else None

    def __enter__(self):
        if self.bundle:
            import ctypes

            ctypes.windll.kernel32.SetDllDirectoryW(None)
        return self

    def __exit__(self, *exc):
        if self.bundle:
            import ctypes

            ctypes.windll.kernel32.SetDllDirectoryW(self.bundle)


class Launcher:
    """Start Savage Wind from the map with SAVAGEWIND_CONTROL=<port> in its environment, so the map can follow
    Link (games/botw) without a launcher script. Nothing in the game or its folder changes: the variable only
    lives in the environment of the process started here. The file started is the one the player picked in the
    file window, or savagewind.exe in the game folder; the page can only ask to start it, never say what. Only for a
    game whose PC port reports Link's position (Game.live_position): Breath of the Wild."""

    lock = threading.Lock()
    proc = None

    @staticmethod
    def exe(state):
        if state.view.live is None:
            return None
        chosen = state.settings.get('game_exe')
        if chosen and game_file_ok(chosen, state.game.exe_names):
            return Path(chosen)
        install = (state.install or {}).get('path')
        if install:
            for name in state.game.exe_names:
                if (Path(install) / name).is_file():
                    return Path(install) / name
        return None

    @classmethod
    def status(cls, state):
        exe = cls.exe(state)
        with cls.lock:
            started = cls.proc is not None and cls.proc.poll() is None
        return {
            'exe': str(exe) if exe else None,
            'chosen': bool(state.settings.get('game_exe')),
            'started': started,
            'port': state.view.live.port if state.view.live else None,
        }

    @classmethod
    def choose(cls, state):
        exe = cls.exe(state)
        if state.view.live is None:
            raise ValueError(f"{state.game.name} can't be started from the map.")
        chosen = pick_game_file(str(exe.parent) if exe else (state.install or {}).get('path'), state.game.exe)
        if chosen:
            if not game_file_ok(chosen, state.game.exe_names):
                raise ValueError(
                    f'Pick {state.game.exe}'
                    + (
                        ' or a .cmd/.bat that starts it.'
                        if WINDOWS
                        else ' or its AppImage (made executable with chmod +x).'
                    )
                )
            with state.lock:
                state.settings['game_exe'] = str(Path(chosen))
                state.save()
        return cls.status(state)

    @classmethod
    def start(cls, state):
        exe = cls.exe(state)
        if not exe:
            raise ValueError(f'{state.game.exe} not found: choose it in Settings -> Live position.')
        with cls.lock:
            if (cls.proc is not None and cls.proc.poll() is None) or game_process_running():
                raise ValueError(
                    'Savage Wind is already running. To follow Link live, close it and start it here again.'
                )
            bundle = getattr(sys, '_MEIPASS', None)
            env = unbundled_env(os.environ, bundle)
            env['SAVAGEWIND_CONTROL'] = str(state.view.live.port)
            install = (state.install or {}).get('path')
            # a binary outside the data folder this map reads: point the game at that folder, as a launcher would
            if (
                exe.name.lower() in state.game.exe_names
                and install
                and Path(install) != exe.parent
                and 'SAVAGEWIND_DATA_ROOT' not in env
            ):
                env['SAVAGEWIND_DATA_ROOT'] = install
            cmd = ['cmd.exe', '/c', str(exe)] if exe.suffix.lower() in LAUNCHERS else [str(exe)]
            # its own process (no console window for a .cmd): closing the map leaves the game running
            kw: dict[str, Any] = (
                {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS}
                if WINDOWS
                else {'start_new_session': True}
            )
            print(f'Starting {exe} with SAVAGEWIND_CONTROL={state.view.live.port}')
            try:
                with _NoBundleDllDirectory(bundle):
                    cls.proc = subprocess.Popen(
                        cmd,
                        cwd=str(exe.parent),
                        env=env,
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        **kw,
                    )
            except OSError as e:
                raise ValueError(f'Could not start {exe.name}: {e}') from e
        return cls.status(state)


# ---------------------------------------------------------------- HTTP


def already_running(host, port):
    try:
        with urllib.request.urlopen(f'http://{host}:{port}/api/ping', timeout=1.5) as r:
            return json.loads(r.read()).get('app') == APP_ID
    except OSError, ValueError:
        return False


def main(games):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--save-dir', help='read saves from this folder instead of the configured install')
    ap.add_argument('--port', type=int, default=int(os.environ.get('PORT', 8788)))
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--browser', action='store_true', help='show the map in your browser instead of the app window')
    ap.add_argument('--no-browser', action='store_true', help="don't open a window or browser (server only)")
    args = ap.parse_args()

    if FROZEN and not WINDOWS:
        # PyInstaller points LD_LIBRARY_PATH at its bundle; the programs this app starts (the browser, the
        # folder picker) need the system's own libraries back.
        orig = os.environ.pop('LD_LIBRARY_PATH_ORIG', None)
        if orig is None:
            os.environ.pop('LD_LIBRARY_PATH', None)
        else:
            os.environ['LD_LIBRARY_PATH'] = orig
    # No console window (Windows exe, Linux binary started from the desktop): keep a log next to the data.
    if FROZEN and not (sys.stdout and sys.stdout.isatty()):
        DATA.mkdir(parents=True, exist_ok=True)
        sys.stdout = sys.stderr = open(LOG, 'a', encoding='utf-8', buffering=1)  # noqa: SIM115 (open while the app runs)
    print(f'--- {APP_NAME} {VERSION} starting {time.ctime()}')
    copied = oldapps.adopt(DATA, OLD_APPS) if OLD_APPS else []
    moved = move_old_data(DATA)

    found = listen(games, args)
    if found is None:
        return
    state, srv = found
    url = f'http://{browse_host(args.host)}:{srv.port}/'
    for note in (PORTABLE_NOTE, *copied, moved):
        if note:
            print(note)
    print(f'Data folder: {DATA}' + (' (portable)' if PORTABLE else ''))
    print(f'Game: {state.game.name}  install: {(state.install or {}).get("path")}  ready={state.ready()}')
    if state.ready() and state.view.needs_game_build():
        print('Map not built from the game files yet: updating in the background')
        state.start_upgrade()
    elif state.ready() and state.view.needs_icons():
        threading.Thread(target=state.view.build_icons, daemon=True).start()
    Ui.url, Ui.server = url, srv
    LAN.port = srv.port
    if state.cfg.get('lan') and args.host == '127.0.0.1':
        LAN.start(state)
    UPDATES.start(state)
    print(f'Serving {url}', flush=True)
    if args.no_browser:
        srv.wait()
    elif args.browser or not run_window(srv, url):
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
        srv.wait()
    print('Stopped.')


PORTS_TRIED = 10  # from --port on


def browse_host(host):
    return 'localhost' if host in ('127.0.0.1', '0.0.0.0') else host


def listen(games, args):
    """The app on the first free port from --port on: (state, server), or None when none is free or the app
    already runs on one of them (a second launch: that one is brought to the front)."""
    for port in range(args.port, args.port + PORTS_TRIED):
        if already_running('127.0.0.1', port):
            print(f'Already running on {port}')
            if not args.no_browser:
                focus_running(port, f'http://{browse_host(args.host)}:{port}/')
            return None
        state = State(games, DATA, args.save_dir)
        srv = EmbeddedServer(make_app(state, SERVICES), args.host, port, static_folders(state))
        try:
            srv.start()
        except OSError:
            continue
        saves = FolderWatch(state.changes)  # (the pages hear of a new save as the game writes it)
        state.follow_saves = saves.follow
        saves.follow(state.view.save_dir)
        return state, srv
    print('No free port found.')
    return None


def run_window(srv, url):
    """Show the page in the app's own window; closing it stops the app. Returns False, before serving
    anything, when pywebview isn't available; the caller then uses the browser. If the window can't open
    (no WebView2 runtime, e.g. an old or stripped-down Windows; no GTK or Qt web view on Linux), it falls
    back to the browser itself. The packaged Linux build has no pywebview and always uses the browser."""
    if FROZEN and not WINDOWS:
        return False
    try:
        import webview
    except ImportError as e:
        print(f'No pywebview ({e}): using the browser')
        return False
    except Exception:
        traceback.print_exc()
        return False
    try:
        webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER'] = True
        window = webview.create_window(
            'Hyrule Progress',
            url + '?app=1',
            width=1400,
            height=900,
            min_size=Ui.MIN_SIZE,
            background_color='#14181d',
            text_select=True,
        )
        if window is None:  # (only when made after webview.start, from another thread)
            raise RuntimeError('pywebview made no window')
        Ui.window = window
        window.events.closing += Ui.save_mini  # closed while mini: keep its place for next time
        window.events.shown += Ui.start_menu_guard
        Ui.mode = 'window'
        webview.start(gui='edgechromium' if WINDOWS else None, private_mode=False, storage_path=str(DATA / 'webview'))
    except Exception:
        traceback.print_exc()
        print('No app window: using the browser')
        Ui.window, Ui.mode = None, 'browser'
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
        srv.wait()
        return True
    srv.stop()  # window closed
    return True


def lan_listener(state, ip, port):
    """The phone view's listener: the page, read-only, on this PC's address on the local network."""
    srv = EmbeddedServer(make_app(state, SERVICES, remote=True), ip, port, static_folders(state))
    srv.start()
    return srv


UPDATES = Updates()
LAN = Lan(lan_listener)
SERVICES = Services(
    window=Ui,
    lan=LAN,
    updates=UPDATES,
    launcher=Launcher,
    pick_folder=pick_folder,
    quit=Ui.quit_soon,
    open_browser=Ui.open_browser,
    old_apps=OLD_APPS,
)


def focus_running(port, url):
    try:
        req = urllib.request.Request(
            f'http://127.0.0.1:{port}/api/focus',
            data=b'{}',
            method='POST',
            headers={CSRF_HEADER: '1', 'Content-Type': 'application/json'},
        )
        with urllib.request.urlopen(req, timeout=3) as r:
            json.loads(r.read())
    except OSError, ValueError:
        webbrowser.open(url)


def run(games):
    """Start the app with these games ({id: Game}): hyrule_progress.app.run, the entry point, passes them."""
    # The map tiles are drawn in worker processes (maptiles.build_tiles): in the packaged app those start the exe
    # again, and this makes them run the worker instead of a second app.
    import multiprocessing

    multiprocessing.freeze_support()
    main(games)
