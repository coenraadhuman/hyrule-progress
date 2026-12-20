"""What both games build alike for the quest list: where a quest starts on the map, and how many starts were found.
Each game finds its own quest giver's spots."""

from collections import Counter
from collections.abc import Iterable, Sequence
from typing import Any

MAX_START_POINTS = 4


def start(giver_spots: Sequence[Any], steps: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """At the giver when the game says where they are, else near the quest's first step with a place on the map."""
    if giver_spots:
        return {'points': list(giver_spots[:MAX_START_POINTS]), 'exact': True}
    first = next((s['points'] for s in steps if s['points']), [])
    return {'points': first[:MAX_START_POINTS], 'exact': False}


def start_counts(quests: Iterable[dict[str, Any]]) -> str:
    starts = Counter(_kind(q['start']) for q in quests)
    return f'starts: {starts["exact"]} exact, {starts["approximate"]} approximate, {starts["none"]} none'


def _kind(start: dict[str, Any]) -> str:
    if start['exact']:
        return 'exact'
    return 'approximate' if start['points'] else 'none'
