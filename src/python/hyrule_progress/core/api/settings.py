"""What the player sets: the page's view settings, their own markers, the update check and the phone view."""

from fastapi import APIRouter

from .. import usermarkers
from ..prefs import keep as keep_prefs
from .context import Body, Ctx, Json, Viewed

router = APIRouter()


@router.get('/api/prefs')
async def prefs(c: Ctx) -> Json:
    """The page's view settings; a phone keeps its own."""
    return Json({} if c.remote else c.state.settings.get('ui') or {})


@router.post('/api/prefs')
def set_prefs(c: Ctx, body: Body) -> Json:
    return Json({'ok': True, 'ui': keep_prefs(c.state, body)})


@router.get('/api/markers')
def markers(v: Viewed) -> Json:
    """The player's own markers (https://github.com/phatnguyen-v1/botw-progress/issues/11); phones see them too."""
    return Json({'markers': usermarkers.load(v.markers)})


@router.post('/api/markers')
def set_markers(c: Ctx, v: Viewed, body: Body) -> Json:
    """The whole list, after every change on the page (a phone's go to the game it looks at)."""
    with c.state.lock:
        kept = usermarkers.save(v.markers, body.get('markers'))
    return Json({'ok': True, 'markers': kept})


@router.get('/api/update')
async def update(c: Ctx) -> Json:
    return Json(c.services.updates.status(c.state))


@router.post('/api/update')
def set_update(c: Ctx, body: Body) -> Json:
    return Json(c.services.updates.set_enabled(c.state, bool(body.get('enabled'))))


def _lan(c: Ctx, status: dict) -> Json:
    return Json({**status, 'markers': c.state.cfg.get('lan_markers') is True})


@router.get('/api/lan')
def lan(c: Ctx) -> Json:
    return _lan(c, c.services.lan.status())


@router.post('/api/lan')
def set_lan(c: Ctx, body: Body) -> Json:
    return _lan(c, c.services.lan.set_enabled(c.state, bool(body.get('enabled'))))


@router.post('/api/lan/markers')
def set_lan_markers(c: Ctx, body: Body) -> Json:
    """Other devices may add and edit markers (switched on this device only)."""
    c.state.cfg['lan_markers'] = body.get('enabled') is True
    c.state.save()
    return _lan(c, c.services.lan.status())
