"""The saves of the game shown (or another device's game, the Call's view): the slots and the progress in one, once
the app is set up. The page asks for both as it opens (then they're pushed, push.py): while no save changed they are
answered from what Saves keeps, without a thread; a changed save is read on one."""

from starlette.concurrency import run_in_threadpool

from ..view import GameView
from .context import ApiError, Context, Json
from .routing import Call, Routes

router = Routes()


def _needs_setup(v: GameView) -> None:
    if not v.ready():
        raise ApiError(409, 'setup required', setup=True)


@router.get('/api/slots')
async def slots(c: Context, call: Call) -> Json:
    v = call.view
    _needs_setup(v)
    listing = v.saves.known_listing() or await run_in_threadpool(v.saves.listing)
    return Json({'save_dir': None if c.remote else str(v.save_dir), **listing, 'job': c.state.job})


@router.get('/api/progress')
async def progress(c: Context, call: Call) -> Json:
    _needs_setup(call.view)
    saves, slot = call.view.saves, call.query.get('slot', '')
    answer = saves.known_progress(slot) or await run_in_threadpool(saves.progress_of, slot)
    if answer is None:
        raise ApiError(404, 'no readable save yet')
    return Json(answer)
