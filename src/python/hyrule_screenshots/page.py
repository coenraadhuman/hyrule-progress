"""The app's page in a headless browser, for hyrule_screenshots: opened as a new player would see it, moved about
the map in map coordinates, clicked and saved as WebP. Nothing the page sends back is kept: its settings and your own
markers are made up in the browser."""

import io
import json
import time
import urllib.request
from pathlib import Path
from typing import Literal

from PIL import Image
from playwright.sync_api import Browser, Page, Route, ViewportSize

VIEWPORT = ViewportSize(width=1400, height=860)
WEBP_QUALITY = 80
# The browser draws the map with the graphics card when it has one (ANGLE on Vulkan), not in software.
GPU_ARGS = ['--use-angle=vulkan', '--enable-features=Vulkan', '--ignore-gpu-blocklist', '--enable-gpu']
SETTLE_MS = 2500  # tiles and labels drawn after a move
HEADERS = {'X-Hyrule-Progress': '1', 'Content-Type': 'application/json'}

# On the page, in map coordinates, through its test hook (window.hyrule, src/web/core/testing.ts): the spot a bit
# below the middle of the view, so a popup above it fits.
GO_JS = """([xy, z]) => {
  const view = hyrule.view(), res = 2 ** -z;
  view.setResolution(res);
  view.setCenter([xy[0], xy[1] + 110 * res]);
}"""
# both ends of the target's line in view
TO_TARGET_JS = """() => {
  const a = hyrule.link(), b = hyrule.target();
  hyrule.view().setCenter([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]);
}"""
# your own markers, made up at offsets from Link (map units), shown and never saved
MINE_JS = """list => {
  const [x, y] = hyrule.link();
  hyrule.setMine(list.map(({ dx, dy, ...mk }) => ({ ...mk, ...hyrule.fromXY([x + dx, y + dy]), y: null, note: '' })));
}"""


def api(base: str, path: str, body: dict) -> None:
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), headers=HEADERS)
    with urllib.request.urlopen(req):
        pass


def read(base: str, path: str) -> dict:
    with urllib.request.urlopen(base + path) as r:
        return json.load(r)


LANG_POLL_S = 2


def set_language(base: str, lang: str) -> str:
    """Switch the app to `lang` (as Settings -> Language does) and wait while it rebuilds the names in it; returns the
    setting it had."""
    was = read(base, '/api/setup')['lang']['setting']
    api(base, '/api/lang', {'lang': lang})
    while (st := read(base, '/api/setup'))['job']['running'] or st['lang']['built'] != st['lang']['effective']:
        time.sleep(LANG_POLL_S)
    return was


# The map whole, as before any tower: the map reveal's own shot turns it on (legend.py)
MADE_UP = {'prefs': {'reveal': False}, 'markers': {'markers': []}, 'update': {'enabled': False}}


def _made_up(route: Route) -> None:
    """A new player's settings (the whole map shown) and no markers of their own; nothing the page sends back is
    kept."""
    if route.request.method == 'GET':
        route.fulfill(json=MADE_UP[route.request.url.rsplit('/', 1)[-1]])
    else:
        route.fulfill(json={'ok': True})


def opened(page: Page, url: str) -> Page:
    """`url` opened in `page` with a new player's made-up settings, once the map is drawn."""
    page.on('pageerror', lambda e: print(f'  page error: {e}'))
    for path in ('prefs', 'markers', 'update'):
        page.route(f'**/api/{path}', _made_up)
    page.goto(url)
    page.wait_for_function('window.hyrule && hyrule.ready()')
    page.wait_for_timeout(SETTLE_MS)
    return page


def open_page(browser: Browser, base: str, game: str) -> Page:
    api(base, '/api/games/show', {'id': game})
    return opened(browser.new_page(viewport=VIEWPORT), base + '/')


def go(page: Page, where: str, zoom: float) -> list[float]:
    """Move to `where` (a JS expression for a map spot, such as `hyrule.link()`) and return it."""
    xy = page.evaluate(where)
    page.evaluate(GO_JS, [xy, zoom])
    page.wait_for_timeout(SETTLE_MS)
    return xy


def click(page: Page, xy: list[float], button: Literal['left', 'right'] = 'left') -> None:
    x, y = screen_xy(page, xy)
    page.mouse.click(x, y, button=button)
    page.wait_for_timeout(800)


def screen_xy(page: Page, xy: list[float]) -> list[float]:
    return page.evaluate('xy => hyrule.screenXY(xy)', xy)


def save(page: Page, out: Path, name: str) -> None:
    png = page.screenshot()
    Image.open(io.BytesIO(png)).save(out / f'{name}.webp', 'WEBP', quality=WEBP_QUALITY, method=6)
    print(f'  {name}.webp')
