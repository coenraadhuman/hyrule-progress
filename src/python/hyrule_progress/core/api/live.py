"""Link's position while the game runs, starting the game with it on, and teleporting (this PC only): for a game
whose PC port reports the position (Game.live_position)."""

from fastapi import APIRouter

from .context import ApiError, Body, Ctx, Json, Viewed

router = APIRouter()


@router.get('/api/live')
async def live(c: Ctx, v: Viewed) -> Json:
    """Where Link is in the game this PC shows (another device looking at the other game: nowhere)."""
    state = c.state
    shown = v.live if v is state.view else None
    return Json(shown.status() if shown else {'live': False, 'reason': 'none'})


@router.post('/api/teleport')
def teleport(c: Ctx, body: Body) -> Json:
    live = c.state.view.live
    if live is None:
        raise ApiError(404, 'not found')
    return Json(live.teleport(body.get('x'), body.get('y'), body.get('z')))


@router.get('/api/game')
async def game(c: Ctx) -> Json:
    """What the Play button starts."""
    return Json(c.services.launcher.status(c.state))


@router.post('/api/game/choose')
def choose(c: Ctx) -> Json:
    """The file window on this PC: the page never sends a path."""
    return Json(c.services.launcher.choose(c.state))


@router.post('/api/game/start')
def start(c: Ctx) -> Json:
    return Json(c.services.launcher.start(c.state))
