"""The app's page in a headless browser, for tools/screenshots.py: opened as a new player would see it, moved about
the map in map coordinates, clicked and saved as WebP. Nothing the page sends back is kept: its settings and your own
markers are made up in the browser."""

import io
import json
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

# Helpers on the page, in map coordinates: Link, the nearest not-found thing of a kind, moving there, clicking it.
HELPERS = """() => {
  const near = (key, from, layer) => {
    const cat = CATS.find(c => c.key === key), flags = state.progress.done[key] || [];
    const left = (state.data[cat.data] || []).filter((o, i) => !flags[i] && layerOf(o.position.y) === layer);
    return left.map(o => toXY(o.position)).sort((a, b) => distance(a, from) - distance(b, from))[0];
  };
  window.shot = {
    link: () => toXY(playerPos()),
    near: (key, layer) => near(key, toXY(playerPos()), layer || state.layer),
    // the spot a bit below the middle, so a popup above it fits
    go: (xy, z) => { view.setResolution(resOf(z)); view.setCenter([xy[0], xy[1] + 110 * resOf(z)]); },
    px: xy => { const p = pixelOf(xy), r = mapEl.getBoundingClientRect(); return [p[0] + r.left, p[1] + r.top]; },
    // both ends of the target's line in view
    toTarget: () => {
      const a = toXY(playerPos()), b = toXY(state.target);
      view.setCenter([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]);
    },
    mine: list => {
      const [x, y] = toXY(playerPos());
      state.mine = list.map(({ dx, dy, ...mk }) => ({ ...mk, ...fromXY([x + dx, y + dy]), y: null, note: '' }));
      renderMine();
      renderLegend();
    },
  };
}"""


def api(base: str, path: str, body: dict) -> None:
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), headers=HEADERS)
    with urllib.request.urlopen(req):
        pass


MADE_UP = {'prefs': {}, 'markers': {'markers': []}, 'update': {'enabled': False}}


def _made_up(route: Route) -> None:
    """A new player's settings and no markers of their own; nothing the page sends back is kept."""
    if route.request.method == 'GET':
        route.fulfill(json=MADE_UP[route.request.url.rsplit('/', 1)[-1]])
    else:
        route.fulfill(json={'ok': True})


def open_page(browser: Browser, base: str, game: str) -> Page:
    api(base, '/api/games/show', {'id': game})
    page = browser.new_page(viewport=VIEWPORT)
    page.on('pageerror', lambda e: print(f'  page error: {e}'))
    page.route('**/api/prefs', _made_up)
    page.route('**/api/markers', _made_up)
    page.route('**/api/update', _made_up)
    page.goto(base + '/')
    page.wait_for_function('state.data && state.progress && sprites.canvas && markerLayer')
    page.evaluate(HELPERS)
    page.wait_for_timeout(SETTLE_MS)
    return page


def go(page: Page, where: str, zoom: float) -> list[float]:
    """Move to `where` (a JS expression for a map spot) and return it."""
    xy = page.evaluate(f'(() => {{ const xy = {where}; shot.go(xy, {zoom}); return xy; }})()')
    page.wait_for_timeout(SETTLE_MS)
    return xy


def click(page: Page, xy: list[float], button: Literal['left', 'right'] = 'left') -> None:
    x, y = page.evaluate('xy => shot.px(xy)', xy)
    page.mouse.click(x, y, button=button)
    page.wait_for_timeout(800)


def save(page: Page, out: Path, name: str) -> None:
    png = page.screenshot()
    Image.open(io.BytesIO(png)).save(out / f'{name}.webp', 'WEBP', quality=WEBP_QUALITY, method=6)
    print(f'  {name}.webp')
