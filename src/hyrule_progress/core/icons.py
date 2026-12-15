"""Map icons drawn from a game's own pictures: UI glyphs cropped, outlined and tinted, compendium photos cut to
a circle, all written as PNGs with a meta.json listing them. Each game says where its pictures are."""

import json
import struct
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from . import texture

SIZE = 96  # output px; markers are drawn at 20-24 css px, so this stays sharp on high-dpi screens
GLYPH_BOX = SIZE - 12  # a glyph's size within its icon, room left for the outline
BC4 = 0x1D  # one channel (red) = coverage
VISIBLE = 100  # masks have faint noise around the glyph: alpha at or below this is not part of it
EDGE = 2  # px of the soft edge kept round a glyph
OUTLINE = (20, 16, 10)  # dark brown, as the game's map icons
FRAME = (232, 214, 160)  # the parchment ring round a photo


def image(data, offset):
    """The BNTX texture at `offset` as an RGBA picture; a one-channel mask becomes white with it as alpha."""
    w, h, bgra, kind = texture.decode_texture(data, offset)
    img = Image.frombytes('RGBA', (w, h), bgra, 'raw', 'BGRA')
    if kind == BC4:
        img = white_with_alpha(img.getchannel('R'))
    return img


def white_with_alpha(channel):
    """A white picture whose alpha is `channel` (the shape of a mask)."""
    return Image.merge('RGBA', (*[Image.new('L', channel.size, 255)] * 3, channel))


def _glyph_box(img):
    """The visible glyph's bounds, with a little of its soft edge; the whole picture when nothing shows."""
    visible = img.getchannel('A').point(lambda v: 255 if v > VISIBLE else 0).getbbox()
    if not visible:
        return (0, 0, *img.size)
    left, top, right, bottom = visible
    return (max(left - EDGE, 0), max(top - EDGE, 0), min(right + EDGE, img.width), min(bottom + EDGE, img.height))


def fit(img, box):
    """Crop to the visible glyph (and a little of its soft edge), scale it to `box` px, centred in an icon."""
    img = img.crop(_glyph_box(img))
    scale = box / max(img.size)  # up or down: some glyphs are only ~25 px in their texture
    img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.Resampling.LANCZOS)
    out = Image.new('RGBA', (SIZE, SIZE))
    out.alpha_composite(img, ((SIZE - img.width) // 2, (SIZE - img.height) // 2))
    return out


def with_outline(img, width=5, opacity=0.85):
    """Dark outline + soft shadow so light icons stay readable on the bright map."""
    alpha = img.getchannel('A')
    edge = alpha.filter(ImageFilter.MaxFilter(width)).filter(ImageFilter.GaussianBlur(1.5))
    edge = edge.point(lambda v: int(v * opacity))
    out = Image.new('RGBA', img.size, (*OUTLINE, 0))
    out.putalpha(edge)
    out.alpha_composite(img)
    return out


def tint(mask, colour):
    """The mask's shape filled with `colour`."""
    out = Image.new('RGBA', mask.size, (*colour, 0))
    out.putalpha(mask.getchannel('A'))
    return out


def glyph_icon(img, kind, colour):
    """A UI glyph as a map icon: a 'mask' is filled with its colour, a 'ui' glyph keeps its own."""
    if kind == 'mask':
        img = tint(img, colour)
    return with_outline(fit(img, GLYPH_BOX))


def photo(img):
    """A picture cut to a circle in a dark-edged parchment ring."""
    side = min(img.size)
    left, top = (img.width - side) // 2, (img.height - side) // 2
    img = img.crop((left, top, left + side, top + side)).resize((SIZE - 8, SIZE - 8), Image.Resampling.LANCZOS)
    mask = Image.new('L', img.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, img.width - 1, img.height - 1), fill=255)
    out = Image.new('RGBA', (SIZE, SIZE))
    ImageDraw.Draw(out).ellipse((0, 0, SIZE - 1, SIZE - 1), fill=(*OUTLINE, 255))
    ImageDraw.Draw(out).ellipse((2, 2, SIZE - 3, SIZE - 3), fill=(*FRAME, 255))
    img.putalpha(ImageChops.multiply(img.getchannel('A'), mask))
    out.alpha_composite(img, (4, 4))
    return out


@dataclass(frozen=True)
class IconSet:
    """A game's icons: {name: (kind, source, colour)}, how to draw one, and the version of the set."""

    recipes: Mapping[str, tuple[str, str, tuple[int, int, int] | None]]
    draw: Callable[[str, str, tuple[int, int, int] | None], Image.Image]
    version: int


def save_all(icon_set, out, log=print):
    """Write <name>.png for every icon that draws, and meta.json listing them; returns the names written.

    An icon whose picture the game files lack, or can't be decoded, is left out: the app keeps its own for it.
    """
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, (kind, src, colour) in icon_set.recipes.items():
        try:
            img = icon_set.draw(kind, src, colour)
        except (KeyError, IndexError, OSError, ValueError, struct.error) as e:
            log(f'icon {name}: {type(e).__name__}: {e}')
            continue
        img.save(out / f'{name}.png', optimize=True)
        written.append(name)
    meta = {'version': icon_set.version, 'icons': written, 'built': int(time.time())}
    (out / 'meta.json').write_text(json.dumps(meta), encoding='utf-8')
    log(f'{len(written)} game icons -> {out}')
    return written
