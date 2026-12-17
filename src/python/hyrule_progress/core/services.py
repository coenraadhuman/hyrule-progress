"""Places to use on a game's map, not to find: Goddess Statues, cooking pots. Nothing in the save says anything of
them, so they are only where they are. Each game says which placed actors are which (`Service`); one place can be
several actors (a statue and its base) or the same actor placed twice, so actors closer than `same` metres are one."""

import re
from dataclasses import dataclass

from .spots import dist, pos


@dataclass(frozen=True)
class Service:
    pattern: str  # the actor names, as a whole (a regular expression)
    key: str  # its list in map_data.json
    same: float  # m: actors this close are one place
    named: bool = False  # named after the place it stands in (a subtitle)


def services(actors, kinds, place_of):
    """{key: [entries]} of `actors` ((name, position) of each placed actor) by `kinds` (Services), the first that
    matches a name. `place_of(position)`: the name of the place a named service stands in."""
    spots = {k.key: [] for k in kinds}
    matchers = [(re.compile(k.pattern), k) for k in kinds]
    for name, t in actors:
        kind = next((k for m, k in matchers if m.fullmatch(name)), None)
        if kind and t is not None and all(dist(t, q) >= kind.same for q in spots[kind.key]):
            spots[kind.key].append(t)
    return {k.key: [_entry(t, k, place_of) for t in spots[k.key]] for k in kinds}


def _entry(t, kind, place_of):
    entry = {'position': pos(t)}
    if kind.named:
        entry['subtitle'] = place_of(t)
    return entry
