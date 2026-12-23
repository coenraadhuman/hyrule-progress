"""The page's view settings (legend, filters, layer, tab, ...) the server keeps per game, so they survive restarts
and are the same in the app window and the browser."""

import json
import threading
from typing import Any, Protocol

PREFS_MAX = 20000  # bytes of view settings kept per game
UI_PREFS = frozenset(
    {
        'off',
        'known',
        'mode',
        'layer',
        'tab',
        'slot',
        'qmode',
        'qtargets',
        'qstarts',
        'qsecrets',
        'qopen',
        'omode',
        'oopen',
        'mystery',
        'hideHints',
        'hideLoot',
        'hideQuests',
        'hideArmor',
        'updateSkip',
        'live',
        'mineOff',
        'reveal',
        'panelHidden',
    }
)


def merged(kept: dict[str, Any], values: Any) -> dict[str, Any]:
    """`kept` with the view settings among `values` (anything else is left out)."""
    if not isinstance(values, dict):
        raise ValueError('prefs must be an object')
    ui = {**kept, **{k: v for k, v in values.items() if k in UI_PREFS}}
    if len(json.dumps(ui)) > PREFS_MAX:
        raise ValueError('prefs too large')
    return ui


class Kept(Protocol):
    """Where they're kept: the shown game's settings in config.json (State)."""

    lock: threading.Lock

    @property
    def settings(self) -> dict[str, Any]: ...

    def save(self) -> None: ...


def keep(kept: Kept, values: Any) -> dict[str, Any]:
    """The page's view settings among `values` kept with the others; all of them."""
    ui = merged(dict(kept.settings.get('ui') or {}), values)
    with kept.lock:
        kept.settings['ui'] = ui
        kept.save()
    return ui


def keep_one(kept: Kept, key: str, value: Any) -> None:
    """A ui pref the server itself keeps (where the mini map window was), next to the page's own."""
    with kept.lock:
        kept.settings['ui'] = {**(kept.settings.get('ui') or {}), key: value}
        kept.save()
