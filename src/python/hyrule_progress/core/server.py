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
import logging
import os
import threading
import time

from . import dialogs, oldapps
from .api import Services, make_app
from .api.files import static_folders
from .applog import start_log
from .appwindow import AppWindow
from .changes import FolderWatch
from .config import move_old_data
from .embedded import EmbeddedServer
from .lan import Lan
from .launcher import Launcher
from .paths import APP_NAME, DATA, FROZEN, LOG, OLD_APPS, PORTABLE, PORTABLE_NOTE, VERSION, WINDOWS
from .running import Running
from .state import State
from .unbundle import restore_system_libraries
from .updates import Updates

log = logging.getLogger(__name__)

DEFAULT_PORT = 8788
PORTS_TRIED = 10  # from --port on
LOCAL = '127.0.0.1'
BROWSER_DELAY_S = 0.6  # the server answers before the browser asks


def options(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--save-dir', help='read saves from this folder instead of the configured install')
    ap.add_argument('--port', type=int, default=int(os.environ.get('PORT', DEFAULT_PORT)))
    ap.add_argument('--host', default=LOCAL)
    ap.add_argument('--browser', action='store_true', help='show the map in your browser instead of the app window')
    ap.add_argument('--no-browser', action='store_true', help="don't open a window or browser (server only)")
    return ap.parse_args(argv)


def browse_host(host):
    return 'localhost' if host in (LOCAL, '0.0.0.0') else host


def page_url(host, port):
    return f'http://{browse_host(host)}:{port}/'


def listen(games, args):
    """The app on the first free port from --port on: (state, server), or None when none is free or the app
    already runs on one of them (a second launch: that one is brought to the front)."""
    for port in range(args.port, args.port + PORTS_TRIED):
        if RUNNING.on(LOCAL, port):
            log.info('Already running on %s', port)
            if not args.no_browser:
                RUNNING.focus(port, page_url(args.host, port))
            return None
        found = _serve_on(games, args, port)
        if found:
            return found
    log.warning('No free port found.')
    return None


def _serve_on(games, args, port):
    state = State(games, DATA, args.save_dir)
    srv = EmbeddedServer(make_app(state, SERVICES), args.host, port, static_folders(state))
    try:
        srv.start()
    except OSError:  # the port is taken: the caller tries the next one
        return None
    saves = FolderWatch(state.changes)  # (the pages hear of a new save as the game writes it)
    state.follow_saves = saves.follow
    saves.follow(state.view.save_dir)
    return state, srv


def report(state, notes):
    for note in filter(None, notes):
        log.info(note)
    log.info('Data folder: %s%s', DATA, ' (portable)' if PORTABLE else '')
    log.info('Game: %s  install: %s  ready=%s', state.game.name, (state.install or {}).get('path'), state.ready())


def catch_up(state):
    """In the background: the map rebuilt when an older version built it, else the map icons drawn when missing."""
    if not state.ready():
        return
    if state.view.needs_game_build():
        log.info('Map not built from the game files yet: updating in the background')
        state.start_upgrade()
    elif state.view.needs_icons():
        threading.Thread(target=state.view.build_icons, daemon=True).start()


def start_services(state, srv, args):
    """The window knows the app's address; the phone view (when it was on, and the app is only on this PC) and the
    update check start."""
    WINDOW.url, WINDOW.server = page_url(args.host, srv.port), srv
    LAN.port = srv.port
    if state.cfg.get('lan') and args.host == LOCAL:
        LAN.start(state)
    UPDATES.start(state)


def show(srv, args):
    """The page in the app window until it is closed; else in the browser (or nowhere: --no-browser) until stopped."""
    log.info('Serving %s', WINDOW.url)
    if args.no_browser:
        srv.wait()
    elif not args.browser and WINDOW.open(WINDOW.url):
        srv.stop()  # the window was closed
    else:
        WINDOW.threads.after(BROWSER_DELAY_S, WINDOW.open_browser)
        srv.wait()


def main(games, argv=None):
    args = options(argv)
    if FROZEN and not WINDOWS:
        restore_system_libraries(os.environ)
    start_log(FROZEN, LOG)
    log.info('--- %s %s starting %s', APP_NAME, VERSION, time.ctime())
    notes = [PORTABLE_NOTE, *(oldapps.adopt(DATA, OLD_APPS) if OLD_APPS else []), move_old_data(DATA)]
    found = listen(games, args)
    if found is None:
        return
    state, srv = found
    report(state, notes)
    catch_up(state)
    start_services(state, srv, args)
    show(srv, args)
    log.info('Stopped.')


def lan_listener(state, ip, port):
    """The phone view's listener: the page, read-only, on this PC's address on the local network."""
    srv = EmbeddedServer(make_app(state, SERVICES, remote=True), ip, port, static_folders(state))
    srv.start()
    return srv


RUNNING = Running()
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


def run(games):
    """Start the app with these games ({id: Game}): hyrule_progress.app.run, the entry point, passes them."""
    # The map tiles are drawn in worker processes (maptiles.build_tiles): in the packaged app those start the exe
    # again, and this makes them run the worker instead of a second app.
    import multiprocessing

    multiprocessing.freeze_support()
    main(games)
