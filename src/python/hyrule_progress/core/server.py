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
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser

from . import dialogs, oldapps
from .api import Services, make_app
from .api.files import static_folders
from .api.guard import CSRF_HEADER
from .appwindow import AppWindow
from .changes import FolderWatch
from .config import move_old_data
from .embedded import EmbeddedServer
from .lan import Lan
from .launcher import Launcher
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
from .windowplace import MIN_SIZE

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
    WINDOW.url, WINDOW.server = url, srv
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
            min_size=MIN_SIZE,
            background_color='#14181d',
            text_select=True,
        )
        if window is None:  # (only when made after webview.start, from another thread)
            raise RuntimeError('pywebview made no window')
        WINDOW.window = window
        window.events.closing += WINDOW.save_mini  # closed while mini: keep its place for next time
        window.events.shown += WINDOW.start_menu_guard
        WINDOW.mode = 'window'
        webview.start(gui='edgechromium' if WINDOWS else None, private_mode=False, storage_path=str(DATA / 'webview'))
    except Exception:
        traceback.print_exc()
        print('No app window: using the browser')
        WINDOW.window, WINDOW.mode = None, 'browser'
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


WINDOW = AppWindow()
UPDATES = Updates()
LAN = Lan(lan_listener)
SERVICES = Services(
    window=WINDOW,
    lan=LAN,
    updates=UPDATES,
    launcher=Launcher(),
    pick_folder=dialogs.pick_folder,
    quit=WINDOW.quit_soon,
    open_browser=WINDOW.open_browser,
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
