"""The app itself: who answers, its window (the mini map), bringing it forward, the browser and quitting."""

from starlette.background import BackgroundTask

from ..paths import APP_ID, VERSION
from .context import Context, Json
from .guard import markers_editable
from .routing import Call, Routes

router = Routes()


@router.get('/api/ping')
async def ping(c: Context, call: Call) -> Json:
    return Json(
        {
            'app': APP_ID,
            'version': VERSION,
            'mode': c.services.window.mode,
            'remote': c.remote,
            'markers': markers_editable(c.remote, c.state.cfg),
        }
    )


@router.get('/api/window')
async def window(c: Context, call: Call) -> Json:
    """Mini map or normal (only in the app window)."""
    ui = c.services.window
    return Json({'view': ui.view, 'window': ui.window is not None})


@router.post('/api/window')
def set_window(c: Context, call: Call) -> Json:
    return Json({'ok': True, 'view': c.services.window.set_view(call.body.get('mode'), c.state)})


@router.post('/api/focus')
def focus(c: Context, call: Call) -> Json:
    """A second launch asks the running app to come forward."""
    c.services.window.focus()
    return Json({'ok': True, 'mode': c.services.window.mode})


@router.post('/api/open-browser')
def open_browser(c: Context, call: Call) -> Json:
    c.services.open_browser()
    return Json({'ok': True})


@router.post('/api/quit')
def quit_app(c: Context, call: Call) -> Json:
    """Quits once the answer is sent."""
    answer = Json({'ok': True})
    answer.background = BackgroundTask(c.services.quit)
    return answer
