"""The app window's sizes and where the mini map goes: back where it was while that is still on a screen (a monitor
may be gone since), else in the bottom right corner of the screen the window is on, above the taskbar. The screens
come from WinForms on Windows (pywebview's window is a WinForms form) and from pywebview elsewhere."""

import logging

from .paths import WINDOWS

log = logging.getLogger(__name__)

MIN_SIZE = (760, 520)  # the normal window: side panel and map
NORMAL_SIZE = (1400, 900)  # the normal window's first size, and the one to go back to when none is known
MINI_SIZE = (360, 360)
MINI_MIN = (240, 240)  # below this the zoom buttons and the way back no longer fit
MINI_MARGIN = 16
TITLE_BAR_PX = 10  # this far into its title bar must be on a screen, so the window can still be dragged
PANEL_PX = 48  # room left for a panel at the bottom, where the screen's usable part isn't known
FALLBACK_AREA = (0, 0, 1280, 720)  # when no screen can be read
SIDES = ('x', 'y', 'w', 'h')  # the mini window kept in the ui prefs


def _on(area, point) -> bool:
    ax, ay, aw, ah = area
    px, py = point
    return ax <= px < ax + aw and ay <= py < ay + ah


def area_at(areas, point):
    """The screen area a point (the window's centre, None when unknown) is on, else the first."""
    return next((a for a in areas if point and _on(a, point)), areas[0])


def _kept(saved, areas):
    if not (isinstance(saved, dict) and all(isinstance(saved.get(k), int) for k in SIDES)):
        return None
    x, y = saved['x'], saved['y']
    width, height = max(saved['w'], MINI_MIN[0]), max(saved['h'], MINI_MIN[1])
    return (x, y, width, height) if any(_on(a, (x + width // 2, y + TITLE_BAR_PX)) for a in areas) else None


def _corner(area):
    ax, ay, aw, ah = area
    width, height = min(MINI_SIZE[0], aw), min(MINI_SIZE[1], ah)
    return ax + aw - width - MINI_MARGIN, ay + ah - height - MINI_MARGIN, width, height


def mini_rect(saved, areas, centre):
    """(x, y, width, height) for the mini window: the one kept (the ui prefs' 'mini') or the corner of the screen the
    window's centre is on."""
    return _kept(saved, areas) or _corner(area_at(areas, centre))


def work_areas(window):
    """Each screen's usable part (without the taskbar), in the units of window.move and window.x."""
    form = getattr(window, 'native', None)
    areas = (WINDOWS and form is not None and _form_areas(form)) or _webview_areas()
    return areas or [FALLBACK_AREA]


def _form_areas(form):
    """WinForms' Screen.WorkingArea, scaled like pywebview's own move."""
    try:
        from System.Windows.Forms import Screen

        k = form._scale or 1
        return [
            (int(a.X / k), int(a.Y / k), int(a.Width / k), int(a.Height / k))
            for a in (sc.WorkingArea for sc in Screen.AllScreens)
        ]
    except Exception:  # pythonnet raises .NET's own errors: logged, and pywebview's screens are asked instead
        log.exception('No screen sizes from Windows')
        return []


def _webview_areas():
    try:
        import webview

        return [(sc.x, sc.y, sc.width, sc.height - PANEL_PX) for sc in webview.screens]
    except Exception:  # no pywebview, or its GUI (GTK, Qt) can't list the screens: logged, a usual size instead
        log.exception('No screen sizes from pywebview')
        return []


def maximized(window) -> bool:
    try:
        return str(window.native.WindowState) == 'Maximized'
    except AttributeError:  # not a WinForms window (GTK or Qt, from source): never asked to stay maximized
        return False


def set_min_size(window, size) -> None:
    """pywebview has no call to change the smallest size once the window is open, and the normal one's is too big for
    the mini map. On Windows its WinForms form (window.native) has it; elsewhere (GTK or Qt, from source) the mini
    window can't get smaller than the normal one's minimum."""
    window.min_size = size
    form = getattr(window, 'native', None)
    if WINDOWS and form is not None:
        _set_form_min_size(form, size)


def _set_form_min_size(form, size) -> None:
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
    except Exception:  # pythonnet raises .NET's own errors: logged, the window keeps the smallest size it had
        log.exception('The window keeps its smallest size')
