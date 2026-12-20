"""Where to get each outfit piece, as both games collect it: `Sources` keeps one source per kind, seller and spot,
first-time ones first; `Places` names a spot after the town it is in or the place nearest to it. Each game finds its
own shops, chests and gifts."""

from collections.abc import Iterable, Sequence
from typing import Any

from .spots import dist

Place = tuple[str, Sequence[float]]  # (name, [x, y, z])

# first-time sources first (quest, gift, amiibo; then chests), shops after; a shop that only restocks what you've
# found yourself goes after the rest
ORDER = {'quest': 0, 'gift': 0, 'amiibo': 0, 'chest': 1, 'shrine': 1, 'shop': 2}
RESTOCK = 2


def source_key(source: dict[str, Any]) -> tuple:
    """What makes two sources the same: kind, who (or which quest), where and the first spot."""
    first = next(iter(source.get('points') or []), ())
    return source['type'], source.get('who') or source.get('quest'), source.get('place'), tuple(first)


class Sources:
    """The 'sources' of each piece, found by any of its levels' actors."""

    def __init__(self, pieces: Iterable[dict[str, Any]]) -> None:
        self.pieces = list(pieces)
        self.by_actor = {level['actor']: p for p in self.pieces for level in p['levels']}

    def add(self, actor: str, source: dict[str, Any]) -> None:
        piece = self.by_actor.get(actor)
        if piece is not None and all(source_key(s) != source_key(source) for s in piece['sources']):
            piece['sources'].append(source)

    def sort(self) -> None:
        for piece in self.pieces:
            piece['sources'].sort(key=lambda s: ORDER[s['type']] + (RESTOCK if s.get('rebuy') else 0))


class Places:
    """A spot on the map in words: a shop's town when it is within `near_town`, else the nearest named place."""

    def __init__(self, towns: Iterable[Place], markers: Iterable[Place], near_town: float) -> None:
        self.towns, self.markers, self.near_town = list(towns), list(markers), near_town

    def near(self, pt: Sequence[float]) -> str:
        return _closest(self.markers, pt)

    def shop(self, pt: Sequence[float]) -> str:
        towns = [t for t in self.towns if dist(t[1], pt) < self.near_town]
        return _closest(towns or self.markers, pt)


def _closest(places: list[Place], pt: Sequence[float]) -> str:
    best = min(places, key=lambda p: dist(p[1], pt), default=None)
    return best[0] if best else ''
