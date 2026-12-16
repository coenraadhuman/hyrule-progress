"""The shown game's saves: the slots and the progress in one, once the app is set up. The page asks for both as it opens
(then they're pushed, push.py): while no save changed they are answered from what Saves keeps, without a thread; a
changed save is read on one."""

from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool

from .context import ApiError, Ctx, Json

router = APIRouter()


def _needs_setup(c: Ctx) -> None:
    if not c.state.ready():
        raise ApiError(409, 'setup required', setup=True)


@router.get('/api/slots')
async def slots(c: Ctx) -> Json:
    _needs_setup(c)
    state = c.state
    listing = state.saves.known_listing() or await run_in_threadpool(state.saves.listing)
    return Json({'save_dir': None if c.remote else str(state.save_dir), **listing, 'job': state.job})


@router.get('/api/progress')
async def progress(c: Ctx, slot: str = '') -> Json:
    _needs_setup(c)
    saves = c.state.saves
    answer = saves.known_progress(slot) or await run_in_threadpool(saves.progress_of, slot)
    if answer is None:
        raise ApiError(404, 'no readable save yet')
    return Json(answer)
