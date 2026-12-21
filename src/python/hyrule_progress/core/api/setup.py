"""Setting the app up: the game folder, building from it, which game is shown and the language."""

from fastapi import APIRouter

from ..i18n import ui_strings
from ..paths import VERSION
from .context import Body, Ctx, Json, Viewed

router = APIRouter()


@router.get('/api/setup')
def setup(c: Ctx, v: Viewed, scan: str = '0') -> Json:
    state = c.state
    if not c.remote:
        return Json(state.setup_status(with_candidates=scan == '1'))
    # what a phone needs, without folder paths
    return Json(
        {
            'version': VERSION,
            'ready': v.ready(),
            'remote': True,
            'job': {'running': state.job['running']},
            'lang': {'effective': v.effective_lang()},
            'game': {'id': v.game.id, 'name': v.game.name, 'live': v.live is not None and v is state.view},
        }
    )


@router.post('/api/setup/browse')
def browse(c: Ctx, body: Body) -> Json:
    """The folder window on this PC, at the folder asked for or the one set up."""
    state = c.state
    start = body.get('initial') or (state.install or {}).get('path')
    chosen = c.services.pick_folder(start, state.game.exe)
    return Json({'path': chosen, 'info': state.inspect(chosen) if chosen else None})


@router.post('/api/setup/check')
def check(c: Ctx, body: Body) -> Json:
    return Json(c.state.inspect(body.get('path', '')))


@router.post('/api/setup/apply')
def apply(c: Ctx, body: Body) -> Json:
    return Json({'ok': True, 'info': c.state.start_setup(body.get('path', ''))})


@router.post('/api/setup/rebuild')
def rebuild(c: Ctx) -> Json:
    c.state.rebuild()
    return Json({'ok': True})


@router.get('/api/games')
async def games(c: Ctx, v: Viewed) -> Json:
    """The games this app shows, which are set up, and which this page shows (a phone's own)."""
    return Json({'games': c.state.game_list(v.game)})


@router.post('/api/games/show')
def show_game(c: Ctx, body: Body) -> Json:
    """Show another game (the page reloads with its map)."""
    c.state.show_game(str(body.get('id', '')))
    return Json({'ok': True, 'games': c.state.game_list()})


@router.get('/api/i18n')
def words(v: Viewed) -> Json:
    """The page's own words, in the language of the game text."""
    return Json(ui_strings(v.effective_lang(), v.game))


@router.post('/api/lang')
def lang(c: Ctx, body: Body) -> Json:
    return Json({'ok': True, 'lang': c.state.set_lang(body.get('lang', 'auto'))})
