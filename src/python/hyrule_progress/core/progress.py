"""What both games read the same way out of a save: Link's position, and the levels of each outfit piece."""

from collections.abc import Callable, Container, Iterable
from typing import Any

MAP_EDGE = 20000  # world units: any farther out is not a real position (an unset or torn value)


def position(x: float, y: float, z: float) -> dict[str, float] | None:
    """Where Link was when the game saved, rounded for the page; None when unset (0, 0, 0) or off the map."""
    if not all(abs(c) < MAP_EDGE for c in (x, y, z)) or (x, y, z) == (0, 0, 0):
        return None
    return {'x': round(x, 1), 'y': round(y, 1), 'z': round(z, 1)}


def outfit_levels(
    outfits: Iterable[dict[str, Any]], had: Callable[[Any], bool], carried: Container[str]
) -> dict[str, list[int]]:
    """{piece id: [best level ever had (-1: never), best level in the inventory now (-1: not carried)]}.

    Each upgrade level is its own actor with its own flag, set when Link first gets it and kept when sold:
    `had(flag)` says whether it is set.
    """
    out = {}
    for piece in (p for s in outfits for p in s['pieces']):
        levels = list(enumerate(piece['levels']))
        ever = max((i for i, lv in levels if lv['flag'] is not None and had(lv['flag'])), default=-1)
        now = max((i for i, lv in levels if lv['actor'] in carried), default=-1)
        out[piece['id']] = [max(ever, now), now]
    return out
