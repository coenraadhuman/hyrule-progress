"""Setting the app up: the game folder, building from it, which game is shown and the language."""

from ..clock import clock_locale
from ..i18n import ui_strings
from ..paths import VERSION
from .context import Context, Json
from .routing import Call, Routes

router = Routes()


@router.get('/api/setup')
def setup(c: Context, call: Call) -> Json:
    state, v = c.state, call.view
    if not c.remote:
        return Json(state.setup_status(with_candidates=call.query.get('scan') == '1'))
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
def browse(c: Context, call: Call) -> Json:
    """The folder window on this PC, at the folder asked for or the one set up."""
    state = c.state
    start = call.body.get('initial') or (state.install or {}).get('path')
    chosen = c.services.pick_folder(start, state.game.exe)
    return Json({'path': chosen, 'info': state.inspect(chosen) if chosen else None})


@router.post('/api/setup/check')
def check(c: Context, call: Call) -> Json:
    return Json(c.state.inspect(call.body.get('path', '')))


@router.post('/api/setup/apply')
def apply(c: Context, call: Call) -> Json:
    return Json({'ok': True, 'info': c.state.start_setup(call.body.get('path', ''))})


@router.post('/api/setup/rebuild')
def rebuild(c: Context, call: Call) -> Json:
    c.state.rebuild()
    return Json({'ok': True})


@router.get('/api/games')
async def games(c: Context, call: Call) -> Json:
    """The games this app shows, which are set up, and which this page shows (a phone's own)."""
    return Json({'games': c.state.game_list(call.view.game)})


@router.post('/api/games/show')
def show_game(c: Context, call: Call) -> Json:
    """Show another game (the page reloads with its map)."""
    c.state.show_game(str(call.body.get('id', '')))
    return Json({'ok': True, 'games': c.state.game_list()})


@router.get('/api/i18n')
def words(c: Context, call: Call) -> Json:
    """The page's own words, in the language of the game text, and (for the page on this computer) the computer's own
    date format: a phone on the network shows dates as the phone does."""
    clock = None if c.remote else clock_locale()
    return Json({**ui_strings(call.view.effective_lang(), call.view.game), 'clock': clock})


@router.post('/api/lang')
def lang(c: Context, call: Call) -> Json:
    return Json({'ok': True, 'lang': c.state.set_lang(call.body.get('lang', 'auto'))})
