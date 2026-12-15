"""The page's view settings (legend, filters, layer, tab, ...) the server keeps per game, so they survive restarts
and are the same in the app window and the browser."""

import json
from typing import Any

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
        'updateSkip',
        'live',
        'mineOff',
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
