"""The app itself: who answers, its window (the mini map), bringing it forward, the browser and quitting."""

from fastapi import APIRouter, BackgroundTasks

from ..paths import APP_ID, VERSION
from .context import Body, Ctx, Json
from .guard import markers_editable

router = APIRouter()


@router.get('/api/ping')
async def ping(c: Ctx) -> Json:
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
async def window(c: Ctx) -> Json:
    """Mini map or normal (only in the app window)."""
    ui = c.services.window
    return Json({'view': ui.view, 'window': ui.window is not None})


@router.post('/api/window')
def set_window(c: Ctx, body: Body) -> Json:
    return Json({'ok': True, 'view': c.services.window.set_view(body.get('mode'), c.state)})


@router.post('/api/focus')
def focus(c: Ctx) -> Json:
    """A second launch asks the running app to come forward."""
    c.services.window.focus()
    return Json({'ok': True, 'mode': c.services.window.mode})


@router.post('/api/open-browser')
def open_browser(c: Ctx) -> Json:
    c.services.open_browser()
    return Json({'ok': True})


@router.post('/api/quit')
def quit_app(c: Ctx, after: BackgroundTasks) -> Json:
    """Quits once the answer is sent."""
    after.add_task(c.services.quit)
    return Json({'ok': True})
