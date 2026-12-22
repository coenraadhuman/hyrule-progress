"""What the player sets: the page's view settings, their own markers, the update check and the phone view."""

from .. import usermarkers
from ..prefs import keep as keep_prefs
from .context import Context, Json
from .routing import Call, Routes

router = Routes()


@router.get('/api/prefs')
async def prefs(c: Context, call: Call) -> Json:
    """The page's view settings; a phone keeps its own."""
    return Json({} if c.remote else c.state.settings.get('ui') or {})


@router.post('/api/prefs')
def set_prefs(c: Context, call: Call) -> Json:
    return Json({'ok': True, 'ui': keep_prefs(c.state, call.body)})


@router.get('/api/markers')
def markers(c: Context, call: Call) -> Json:
    """The player's own markers (https://github.com/phatnguyen-v1/botw-progress/issues/11); phones see them too."""
    return Json({'markers': usermarkers.load(call.view.markers)})


@router.post('/api/markers')
def set_markers(c: Context, call: Call) -> Json:
    """The whole list, after every change on the page (a phone's go to the game it looks at)."""
    with c.state.lock:
        kept = usermarkers.save(call.view.markers, call.body.get('markers'))
    return Json({'ok': True, 'markers': kept})


@router.get('/api/update')
async def update(c: Context, call: Call) -> Json:
    return Json(c.services.updates.status(c.state))


@router.post('/api/update')
def set_update(c: Context, call: Call) -> Json:
    return Json(c.services.updates.set_enabled(c.state, bool(call.body.get('enabled'))))


def _lan(c: Context, status: dict) -> Json:
    return Json({**status, 'markers': c.state.cfg.get('lan_markers') is True})


@router.get('/api/lan')
def lan(c: Context, call: Call) -> Json:
    return _lan(c, c.services.lan.status())


@router.post('/api/lan')
def set_lan(c: Context, call: Call) -> Json:
    return _lan(c, c.services.lan.set_enabled(c.state, bool(call.body.get('enabled'))))


@router.post('/api/lan/markers')
def set_lan_markers(c: Context, call: Call) -> Json:
    """Other devices may add and edit markers (switched on this device only)."""
    c.state.cfg['lan_markers'] = call.body.get('enabled') is True
    c.state.save()
    return _lan(c, c.services.lan.status())
