"""The pictures a marker's card shows, taken from the player's own game files at setup: a boss's Compendium photo, a
chest's contents (its photo, or else its inventory icon). A variant the game has no picture of has its base kind's
(Enemy_Giant_Junior_AllDay: Enemy_Giant_Junior's). Each is drawn once into assets/pictures/ as WebP, with meta.json
saying which picture each name the map data asks for has. Each game says where its pictures are (build_pictures.py)."""

import struct
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image

from . import jsonfile

FOLDER = 'pictures'
MAX_SIDE = 640  # px: twice the card's width in the side panel, so it stays sharp on high-dpi screens
QUALITY = 80
MIN_PARTS = 2  # Enemy_Giant, never Enemy alone: a base kind keeps its family's name


def _own_name(name: str) -> Iterable[str]:
    return (name,)


@dataclass(frozen=True)
class Source:
    """A game's pictures: the names it has one for, how to draw one, and what else a name may be called."""

    names: frozenset[str]
    draw: Callable[[str], Image.Image]
    aliases: Callable[[str], Iterable[str]] = field(default=_own_name)


def wanted(map_data: Mapping[str, Any]) -> list[str]:
    """The names the markers ask for, once each: a chest's contents, else the marker's own kind."""
    places = (o for v in map_data.values() if isinstance(v, list) for o in v if isinstance(o, dict))
    return sorted({name for o in places if (name := o.get('drop') or o.get('actor'))})


def _bases(name: str) -> Iterable[str]:
    """The name, then the kinds it is a variant of: Enemy_Giant_Junior_AllDay, Enemy_Giant_Junior, Enemy_Giant."""
    parts = name.split('_')
    return (name, *('_'.join(parts[:n]) for n in range(len(parts) - 1, MIN_PARTS - 1, -1)))


def resolve(name: str, have: frozenset[str], aliases: Callable[[str], Iterable[str]] = _own_name) -> str | None:
    """The picture of `name`: its own, or its base kind's; the first of its `aliases` that has one."""
    return next((base for alias in aliases(name) for base in _bases(alias) if base in have), None)


def _save(img: Image.Image, path: Path) -> None:
    img = img.copy()
    img.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
    img.save(path, 'WEBP', quality=QUALITY)


def _drawn(source: Source, picture: str, out: Path, log: Callable[[str], object]) -> bool:
    try:
        _save(source.draw(picture), out / f'{picture}.webp')
    except (KeyError, IndexError, OSError, ValueError, struct.error) as e:
        log(f'picture {picture}: {type(e).__name__}: {e}')
        return False
    return True


def save_all(source: Source, assets: Path, log: Callable[[str], object] = print) -> dict[str, str]:
    """Draw the picture of every name the map data asks for that has one; returns {name: picture}, as meta.json."""
    out = assets / FOLDER
    out.mkdir(parents=True, exist_ok=True)
    names = wanted(jsonfile.read(assets / 'map_data.json') or {})
    asked = {name: picture for name in names if (picture := resolve(name, source.names, source.aliases))}
    drawn = {picture for picture in sorted(set(asked.values())) if _drawn(source, picture, out, log)}
    found = {name: picture for name, picture in asked.items() if picture in drawn}
    jsonfile.write(out / 'meta.json', {'pictures': found, 'built': int(time.time())})
    log(f'{len(drawn)} pictures -> {out}')
    return found
