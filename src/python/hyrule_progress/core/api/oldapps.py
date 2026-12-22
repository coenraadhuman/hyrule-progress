"""Settings -> the old app of the game shown (BotW Progress Map, TotK Progress Map): what it kept, importing from it
and exporting the markers back to it. On this PC only (core/api/guard.py)."""

from ..oldapps import OldApp
from .context import Context, Json
from .routing import Call, Routes

router = Routes()
NOT_HERE = 'The old apps are only looked for in the installed app, not running from source or portable.'


def _old_app(c: Context) -> OldApp:
    if c.services.old_apps is None:
        raise ValueError(NOT_HERE)
    return OldApp(c.services.old_apps, c.state.game.id)


@router.get('/api/oldapp')
def old_app(c: Context, call: Call) -> Json:
    if c.services.old_apps is None:
        return Json({'available': False})
    return Json({'available': True, **_old_app(c).status(c.state.settings)})


@router.post('/api/oldapp/import')
def take(c: Context, call: Call) -> Json:
    """Its markers, added to these; and for a game not set up here yet its settings, setting the game up from its
    install folder."""
    app, state = _old_app(c), c.state
    with state.lock:
        added = app.take_markers(state.view.markers)
    settings = app.settings_for(state.settings)
    if settings:
        state.settings.update({k: v for k, v in settings.items() if k != 'install_dir'})
        state.start_setup(settings['install_dir'])
    return Json({'ok': True, 'markers': added, 'settings': bool(settings)})


@router.post('/api/oldapp/export')
def give(c: Context, call: Call) -> Json:
    """These markers, added to the old app's."""
    app, state = _old_app(c), c.state
    with state.lock:
        added = app.give_markers(state.view.markers)
    return Json({'ok': True, 'markers': added})
