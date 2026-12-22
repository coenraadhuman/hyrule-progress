"""Link's position while the game runs, starting the game with it on, and teleporting (this PC only): for a game
whose PC port reports the position (Game.live_position)."""

from .context import ApiError, Context, Json
from .routing import Call, Routes

router = Routes()


@router.get('/api/live')
async def live(c: Context, call: Call) -> Json:
    """Where Link is in the game this PC shows (another device looking at the other game: nowhere)."""
    state, v = c.state, call.view
    shown = v.live if v is state.view else None
    return Json(shown.status() if shown else {'live': False, 'reason': 'none'})


@router.post('/api/teleport')
def teleport(c: Context, call: Call) -> Json:
    live = c.state.view.live
    if live is None:
        raise ApiError(404, 'not found')
    body = call.body
    return Json(live.teleport(body.get('x'), body.get('y'), body.get('z')))


@router.get('/api/game')
async def game(c: Context, call: Call) -> Json:
    """What the Play button starts."""
    return Json(c.services.launcher.status(c.state))


@router.post('/api/game/choose')
def choose(c: Context, call: Call) -> Json:
    """The file window on this PC: the page never sends a path."""
    return Json(c.services.launcher.choose(c.state))


@router.post('/api/game/start')
def start(c: Context, call: Call) -> Json:
    return Json(c.services.launcher.start(c.state))
