"""The outfit list's pictures: each piece's inventory picture from the game files as a small WebP,
<piece id>.webp. Each game says where it keeps an actor's picture and how to read it (`Pictures`)."""

import io
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image

from .gamefiles import UNREADABLE

SIZE = 96  # px at most; shown at 40-48 css px in the list and 112 when open
QUALITY = 88


@dataclass(frozen=True)
class Pictures:
    """Where a game keeps the inventory picture of an actor (None: it has none), and how to read that file."""

    path: Callable[[str], str | None]
    read: Callable[[str], Image.Image]


def webp(img: Image.Image) -> bytes:
    """The picture as a WebP of at most SIZE (a smaller one stays as it is)."""
    img.thumbnail((SIZE, SIZE), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, 'WEBP', quality=QUALITY, method=6)
    return buf.getvalue()


def write(pictures: Pictures, pieces: Iterable[dict[str, Any]], out_dir: Path, log: Callable[[str], None]) -> None:
    """Write each piece's picture to out_dir and set its 'icon'. A piece may show another actor's picture
    ('iconActor'), else its own; the list works without the ones that can't be read."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written = sum(_write_one(pictures, piece, out_dir, log) for piece in pieces)
    log(f'outfits: {written} icons -> {out_dir}')


def _write_one(pictures: Pictures, piece: dict[str, Any], out_dir: Path, log: Callable[[str], None]) -> bool:
    for actor in dict.fromkeys(a for a in (piece.get('iconActor'), piece['id']) if a):
        path = pictures.path(actor)
        if path is None:
            continue
        try:
            (out_dir / f'{piece["id"]}.webp').write_bytes(webp(pictures.read(path)))
        except UNREADABLE as e:
            log(f'outfits: no icon for {actor}: {type(e).__name__}: {e}')
            continue
        piece['icon'] = True
        return True
    return False
