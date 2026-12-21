"""The player's own map markers (#11): spots they mark themselves, with a colour, an icon, a title and a note.

They are the player's data, not the game's: kept in markers.json in the app's data folder, the same in the app
window and the browser, and shown read-only on phones. The page sends the whole list after every change; what it
sends is checked here before it is written.
"""

import json
import math
import os
from pathlib import Path

# The page has a picker for each (src/web/core/mine.ts MARKER_COLORS, MARKER_ICONS). One it doesn't know (from a
# newer version) becomes the first.
COLORS = ('red', 'orange', 'yellow', 'green', 'blue', 'purple', 'white')
ICONS = ('star', 'mushroom', 'plant', 'animal', 'ore', 'chest', 'weapon', 'question')
TITLE_MAX = 80
NOTE_MAX = 500
ID_MAX = 40
MAX_MARKERS = 2000


def _optional_number(m, key):
    return None if m.get(key) is None else _number(m, key)


def _number(m, key):
    v = m.get(key)
    # (bool is an int in Python, but never a position)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f'marker {key} must be a number')
    return float(v)


def _text(m, key, limit):
    v = m.get(key, '')
    if not isinstance(v, str):
        raise ValueError(f'marker {key} must be text')
    return v.strip()[:limit]


def _marker(m):
    if not isinstance(m, dict):
        raise ValueError('a marker must be an object')
    mid = m.get('id')
    if not isinstance(mid, str) or not 0 < len(mid) <= ID_MAX:
        raise ValueError('a marker needs an id')
    return {
        'id': mid,
        'x': _number(m, 'x'),
        'y': _optional_number(m, 'y'),
        'z': _number(m, 'z'),
        'color': m.get('color') if m.get('color') in COLORS else COLORS[0],
        'icon': m.get('icon') if m.get('icon') in ICONS else ICONS[0],
        'title': _text(m, 'title', TITLE_MAX),
        'note': _text(m, 'note', NOTE_MAX),
    }


def clean(markers):
    """The markers as they are kept: checked, only the known fields. ValueError when the list can't be kept."""
    if not isinstance(markers, list):
        raise ValueError('markers must be a list')
    if len(markers) > MAX_MARKERS:
        raise ValueError(f'at most {MAX_MARKERS} markers')
    out = [_marker(m) for m in markers]
    if len({m['id'] for m in out}) != len(out):
        raise ValueError('two markers have the same id')
    return out


def load(path):
    """The kept markers; none when there is no file yet, or it can't be read."""
    try:
        return clean(json.loads(Path(path).read_text(encoding='utf-8')))
    except OSError, ValueError:
        return []


def save(path, markers):
    """Check the markers and keep them; written to a new file first, so a failed write leaves the old one."""
    kept = clean(markers)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + '.part')
    part.write_text(json.dumps(kept, ensure_ascii=False, indent=1), encoding='utf-8')
    os.replace(part, path)
    return kept


def merge(path, markers):
    """Add to the markers kept in `path` those of `markers` it doesn't have (by id: a marker it has stays as it is).
    Says how many were added; ValueError when the list would get too long."""
    kept = load(path)
    have = {m['id'] for m in kept}
    added = [m for m in markers if m['id'] not in have]
    save(path, kept + added)
    return len(added)
