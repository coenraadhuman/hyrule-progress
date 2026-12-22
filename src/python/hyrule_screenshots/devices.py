"""The README's picture: the map on a PC, on a tablet held upright and on a phone with its panel open, in one image.
The tablet and the phone open the phone view (the address other devices open), turned on for the shot only."""

import io
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter
from playwright.sync_api import Browser, Page, ViewportSize

from .page import SETTLE_MS, VIEWPORT, WEBP_QUALITY, api, go, opened, read, screen_xy

CANVAS = (1400, 860)
BEZEL = (11, 13, 16, 255)
SHADOW_BLUR = 14
# the phone view keeps its settings in the browser: a new player's, as the PC's are made up (page.py)
NEW_PHONE = "for (const game of ['botwp.', 'totkp.']) localStorage.setItem(game + 'phone.reveal', 'false');"


@dataclass(frozen=True)
class Device:
    viewport: ViewportSize
    touch: bool
    scale: float  # of its screenshot in the picture
    at: tuple[int, int]  # its top left corner in the picture
    bezel: int
    corner: int


PC = Device(VIEWPORT, False, 0.62, (0, 30), 8, 12)
TABLET = Device(ViewportSize(width=768, height=1024), True, 0.56, (560, 200), 12, 26)
PHONE = Device(ViewportSize(width=390, height=844), True, 0.7, (1070, 160), 10, 32)


def shot_of(browser: Browser, url: str, device: Device) -> Page:
    context = browser.new_context(viewport=device.viewport, is_mobile=device.touch, has_touch=device.touch)
    context.add_init_script(NEW_PHONE)
    return opened(context.new_page(), url)


def shrine_popup(page: Page) -> None:
    """Zoomed in on a shrine, its popup opened with a tap."""
    x, y = screen_xy(page, go(page, 'hyrule.nearest("shrine")', 2.5))
    page.touchscreen.tap(x, y)
    page.wait_for_timeout(SETTLE_MS)


def framed(page: Page, device: Device) -> Image.Image:
    """The page's screenshot scaled, in a bezel with rounded corners."""
    screen = Image.open(io.BytesIO(page.screenshot())).convert('RGBA')
    width, height = (round(side * device.scale) for side in screen.size)
    b = device.bezel
    frame = Image.new('RGBA', (width + 2 * b, height + 2 * b), BEZEL)
    frame.paste(screen.resize((width, height), Image.Resampling.LANCZOS), (b, b))
    mask = Image.new('L', frame.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *frame.size), device.corner, fill=255)
    frame.putalpha(mask)
    return frame


def lay(picture: Image.Image, frame: Image.Image, at: tuple[int, int]) -> None:
    """`frame` on `picture` at `at`, with a soft shadow under it."""
    shadow = Image.new('RGBA', picture.size, (0, 0, 0, 0))
    x, y = at[0] + 6, at[1] + 10
    shadow.paste((0, 0, 0, 150), (x, y, x + frame.width, y + frame.height), frame.getchannel('A'))
    picture.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(SHADOW_BLUR)))
    picture.alpha_composite(frame, at)


def phone_url(base: str) -> tuple[str, bool]:
    """The phone view's address, turned on if it was off; and whether it was on."""
    was_on = read(base, '/api/lan')['enabled']
    if not was_on:
        api(base, '/api/lan', {'enabled': True})
    return read(base, '/api/lan')['url'], was_on


def frames(browser: Browser, base: str) -> list[tuple[Image.Image, tuple[int, int]]]:
    url, was_on = phone_url(base)
    try:
        pc, tablet, phone = (shot_of(browser, u, d) for u, d in ((base + '/', PC), (url, TABLET), (url, PHONE)))
        shrine_popup(tablet)
        phone.locator('#panel-toggle').tap()
        phone.wait_for_timeout(600)
        return [(framed(page, d), d.at) for page, d in ((pc, PC), (tablet, TABLET), (phone, PHONE))]
    finally:
        if not was_on:
            api(base, '/api/lan', {'enabled': False})


def devices(browser: Browser, base: str, out: Path) -> None:
    """PC, tablet and phone, overlapping from left to right, on a see-through background."""
    api(base, '/api/games/show', {'id': 'botw'})
    picture = Image.new('RGBA', CANVAS, (0, 0, 0, 0))
    for frame, at in frames(browser, base):
        lay(picture, frame, at)
    picture.save(out / 'devices.webp', 'WEBP', quality=WEBP_QUALITY, method=6)
    print('  devices.webp')
