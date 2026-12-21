"""How the page is shown: in the app's own window (pywebview: Edge WebView2 on Windows, GTK or Qt on Linux when
running from source) or in the browser (always, in the packaged Linux build).

The app window can turn into the mini map (/api/window): a small window in a corner of the screen that stays on top
of the game, with only the map following Link. The normal window keeps its size and place to go back to; the mini
one's are kept in the ui prefs (key 'mini', written here, never by the page) for next time."""

import logging
import webbrowser
from importlib import import_module
from typing import Any

from . import prefs
from .menuguard import guard
from .paths import DATA, FROZEN, WINDOWS
from .threads import Threads
from .windowplace import MIN_SIZE, MINI_MIN, NORMAL_SIZE, maximized, mini_rect, set_min_size, work_areas

log = logging.getLogger(__name__)

QUIT_DELAY_S = 0.3  # quitting from the page waits this long, so the page gets its answer first
VIEWS = ('mini', 'normal')
TITLE = 'Hyrule Progress'
BACKGROUND = '#14181d'  # the page's own, shown while it loads


def _pywebview():
    """pywebview, or None: the packaged Linux build leaves it out, and running from source it may not be there."""
    if FROZEN and not WINDOWS:
        return None
    try:
        return import_module('webview')
    except ImportError as e:
        log.info('No pywebview (%s): using the browser', e)
    except Exception:  # an install that fails to load: logged, the browser instead
        log.exception('pywebview could not load: using the browser')
    return None


def _centre(window):
    return window.x + window.width // 2, window.y + window.height // 2


class AppWindow:
    """The page's window. browse: opens a page in the browser; threads: where quitting and the menu guard run. The
    server sets url and server at start, and window (pywebview's) and mode once the app window is open."""

    def __init__(self, browse=webbrowser.open, threads=None):
        self.browse = browse
        self.threads = threads or Threads()
        self.mode = 'browser'
        self.window: Any = None  # pywebview's window, once there is one
        self.url = ''
        self.server: Any = None  # the app's EmbeddedServer
        self.view = 'normal'
        self.normal = None  # (x, y, width, height, maximized) before going mini
        self.state = None

    def open(self, url) -> bool:
        """The page in the app's own window, until it is closed: False when there is none (no pywebview, or its GUI
        can't open one: no WebView2 runtime on an old or stripped-down Windows, no GTK or Qt web view on Linux), and
        the caller uses the browser."""
        webview = _pywebview()
        if webview is None:
            return False
        try:
            self._show(webview, url)
        except (
            Exception
        ):  # each GUI (WebView2 through pythonnet, GTK, Qt) fails its own way: logged, the browser instead
            log.exception('No app window: using the browser')
            self.window, self.mode = None, 'browser'
            return False
        return True

    def _show(self, webview, url) -> None:
        webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER'] = True
        window = webview.create_window(
            TITLE,
            url + '?app=1',
            width=NORMAL_SIZE[0],
            height=NORMAL_SIZE[1],
            min_size=MIN_SIZE,
            background_color=BACKGROUND,
            text_select=True,
        )
        if window is None:  # (only when made after webview.start, from another thread)
            raise RuntimeError('pywebview made no window')
        self.window = window
        window.events.closing += self.save_mini  # closed while mini: keep its place for next time
        window.events.shown += self.start_menu_guard
        self.mode = 'window'
        webview.start(gui='edgechromium' if WINDOWS else None, private_mode=False, storage_path=str(DATA / 'webview'))

    def focus(self) -> None:
        """Bring the window to the front (a second launch of the app asks for this)."""
        w = self.window
        if not w:
            if self.url:
                self.browse(self.url)
            return
        try:
            w.restore()
            w.show()
            w.on_top = True
            w.on_top = self.view == 'mini'  # the mini map stays on top
        except Exception:  # pywebview's GUI (WinForms through pythonnet, GTK, Qt) raises its own errors: logged
            log.exception('The window could not come to the front')

    def set_view(self, view, state) -> str:
        """The mini map or the normal window."""
        w = self.window
        if not w:
            raise ValueError('only in the app window')
        if view not in VIEWS:
            raise ValueError('mode must be mini or normal')
        self.state = state
        if view != self.view:
            self._to_mini(w, state) if view == 'mini' else self._to_normal(w)
            self.view = view
        return view

    def _to_mini(self, w, state) -> None:
        maxed = maximized(w)
        if maxed:
            w.restore()
        self.normal = (w.x, w.y, w.width, w.height, maxed)
        x, y, width, height = mini_rect((state.settings.get('ui') or {}).get('mini'), work_areas(w), _centre(w))
        set_min_size(w, MINI_MIN)
        w.resize(width, height)
        w.move(x, y)
        w.on_top = True

    def _to_normal(self, w) -> None:
        self.save_mini()
        w.on_top = False
        set_min_size(w, MIN_SIZE)
        x, y, width, height, maxed = self.normal or (None, None, *NORMAL_SIZE, False)
        w.resize(max(width, MIN_SIZE[0]), max(height, MIN_SIZE[1]))
        if x is not None:
            w.move(x, y)
        if maxed:
            w.maximize()

    def save_mini(self) -> None:
        """Keep where the mini window is now (the player may have moved or resized it) for next time."""
        w, state = self.window, self.state
        if self.view != 'mini' or not (w and state):
            return
        try:
            prefs.keep_one(state, 'mini', {'x': w.x, 'y': w.y, 'w': w.width, 'h': w.height})
        except Exception:  # (while closing) the window's GUI or writing the prefs: logged, only its place is lost
            log.exception("The mini map's place could not be kept")

    def start_menu_guard(self) -> None:
        """Windows: a thread that cancels the window's invisible system menu (menuguard.py)."""
        if not WINDOWS:
            return
        try:
            hwnd = self.window.native.Handle.ToInt64()
        except AttributeError:
            log.warning('No menu guard: not a WinForms window')
            return
        self.threads.now(lambda: guard(hwnd))

    def quit(self) -> None:
        if self.window:
            self.window.destroy()  # ends webview.start(); main() then stops the server
        else:
            self.server.stop()

    def open_browser(self) -> None:
        self.browse(self.url)

    def quit_soon(self) -> None:
        """Quit from the page: on a thread of its own, after the answer has gone out."""
        self.threads.after(QUIT_DELAY_S, self.quit)
