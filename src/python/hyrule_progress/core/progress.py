"""What both games read the same way out of a save: the answer's parts, which objects are done, Link's position, the
levels of each outfit piece and the materials carried. Each game's savefile.load(path) gives its Save."""

from collections.abc import Callable, Container, Iterable, Mapping
from typing import Any, Protocol

from .game import Assets

MAP_EDGE = 20000  # world units: any farther out is not a real position (an unset or torn value)

Rule = Callable[[str, dict[str, Any]], bool]  # (category, map object) -> done


class Save(Protocol):
    """One save file, read once: what it says of each part of the answer."""

    def info(self) -> dict[str, Any]:
        """What the slot list shows: version id and play time (seconds)."""
        ...

    def player(self) -> dict[str, float] | None: ...

    def done(self, map_data: Mapping[str, Any]) -> dict[str, list[bool]]:
        """{category: [done or not, per object in map_data order]}."""
        ...

    def found(self, map_data: Mapping[str, Any]) -> dict[str, list[bool]]:
        """Objects found but not done yet (shrines)."""
        ...

    def quests(self, quests: dict[str, Any]) -> dict[str, list]:
        """{quest id: [status, step, can start, ...]} for the quests of quests.json."""
        ...

    def outfits(self, sets: list[dict[str, Any]]) -> tuple[dict[str, list[int]], dict[str, int]]:
        """(outfit_levels of each piece, materials carried)."""
        ...


def read(save: Save, assets: Assets) -> dict[str, Any]:
    """What is done in a save, matched against the built data; quests and outfits only when they were built."""
    map_data = assets.map_data or {}
    result = {**save.info(), 'player': save.player(), 'done': save.done(map_data), 'found': save.found(map_data)}
    if assets.quests:
        result['quests'] = save.quests(assets.quests)
    if assets.outfits:
        result['outfits'], result['materials'] = save.outfits(assets.outfits['sets'])
    return result


def nothing_to_do(category: str, obj: dict[str, Any]) -> bool:
    """The rule of a place to use (a cooking pot) or of what comes back (a Lynel): never done."""
    return False


def layers(
    categories: Mapping[str, tuple[str, str]], map_data: Mapping[str, Any], rules: Mapping[str, Rule]
) -> dict[str, list[bool]]:
    """{category: [done or not, per object]}: `categories` maps each to (its map_data.json key, its rule's name)."""
    return {cat: [rules[rule](cat, obj) for obj in map_data.get(key, [])] for cat, (key, rule) in categories.items()}


def materials(carried: Iterable[tuple[str, int]]) -> dict[str, int]:
    """{item actor: count} of the inventory's (name, count) slots: the same item in several slots adds up."""
    counts: dict[str, int] = {}
    for name, count in carried:
        if name and count > 0:
            counts[name] = counts.get(name, 0) + count
    return counts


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
