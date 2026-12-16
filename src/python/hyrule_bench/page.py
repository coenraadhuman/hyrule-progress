"""The page in headless Chromium: how long until it has loaded everything a player waits for, how long a map move
takes to bring its tiles, and a reload with a warm cache. Each run has a cold cache of its own.

The original apps load Leaflet from a CDN: it comes from a local copy instead (Bench.cdn), so the network stays out of
the numbers. Hyrule Progress serves its own map library (OpenLayers, bundled by bun)."""

import json
import statistics
import time
from pathlib import Path

from playwright.sync_api import Browser, Page, Request, Route, ViewportSize, sync_playwright

from . import frames

VIEWPORT = ViewportSize(width=1400, height=860)
# The browser draws with the graphics card when it has one (ANGLE on Vulkan), not in software, as a player's does.
GPU_ARGS = ['--use-angle=vulkan', '--enable-features=Vulkan', '--ignore-gpu-blocklist', '--enable-gpu']
QUIET_MS = 500  # nothing loading for this long: the page has settled
FIRST_REQUEST_S = 2.0  # after a map move, the tiles are asked for within this time
# Waits for the page to draw a frame: it can't while its main thread is busy (building the markers), when it asks for
# nothing either, which would otherwise count as quiet.
NEXT_FRAME = 'new Promise(done => requestAnimationFrame(() => done()))'
SETTLE_LIMIT_S = 30
# Asked on a timer (Link's position, the update check, the Play button) or POSTed (view settings, which Playwright
# never reports finished): not what a player waits for.
POLLED = ('/api/live', '/api/update', '/api/game', '/api/prefs')
MEDIANS = ('dom_ms', 'load_ms', 'settled_ms', 'move_ms', 'warm_reload_ms', 'requests', 'kb', 'move_requests')


# Leaflet (the original apps) or OpenLayers (Hyrule Progress): the same zoom and pans, in screen pixels.
MOVE_JS = """pans => {
  if (map.panBy) {
    map.setZoom(map.getMaxZoom() - 1, {animate: false});
    for (const p of pans) map.panBy(p, {animate: false});
    return;
  }
  const view = map.getView();
  view.setResolution(view.getMinResolution() * 2);  // one zoom step below the closest, as in Leaflet
  for (const [dx, dy] of pans) view.adjustCenter([dx * view.getResolution(), -dy * view.getResolution()]);
}"""


def counted(req: Request) -> bool:
    return req.method == 'GET' and not any(p in req.url for p in POLLED)


class Network:
    """What the page loads: requests still open, when the last one ended, how many and how big."""

    def __init__(self, page: Page):
        self.pending, self.count, self.bytes, self.last = 0, 0, 0, time.perf_counter()
        page.on('request', self._started)
        page.on('requestfinished', self._finished)
        page.on('requestfailed', self._failed)

    def _started(self, req: Request) -> None:
        if counted(req):
            self.pending += 1
            self.count += 1
            self.last = time.perf_counter()

    def _finished(self, req: Request) -> None:
        if counted(req):
            self._ended()
            self.bytes += req.sizes()['responseBodySize']

    def _failed(self, req: Request) -> None:
        if counted(req):
            self._ended()

    def _ended(self) -> None:
        self.pending -= 1
        self.last = time.perf_counter()

    def _quiet(self, t0: float) -> bool:
        started = self.last >= t0 or time.perf_counter() - t0 > FIRST_REQUEST_S
        return started and self.pending <= 0 and (time.perf_counter() - self.last) * 1000 >= QUIET_MS

    def settle(self, page: Page, t0: float) -> int:
        """Milliseconds from t0 until the last request it waited for ended."""
        while time.perf_counter() - t0 < SETTLE_LIMIT_S and not self._quiet(t0):
            page.evaluate(NEXT_FRAME)
            page.wait_for_timeout(25)
        return round(max(self.last - t0, 0) * 1000)


def _local_cdn(cdn: Path):
    def fulfill(route: Route) -> None:
        name = route.request.url.rsplit('/', 1)[-1]
        kind = 'text/css' if name.endswith('.css') else 'application/javascript'
        route.fulfill(body=(cdn / name).read_bytes(), content_type=kind)

    return fulfill


def _move_map(page: Page) -> None:
    """Zoom to the most detailed tiles and pan both ways: tiles nobody has asked for yet."""
    page.evaluate(MOVE_JS, [[600, 300], [-1200, -200]])


def _open(page: Page, url: str, net: Network) -> dict:
    t0 = time.perf_counter()
    page.goto(url, wait_until='load')
    loaded = round((time.perf_counter() - t0) * 1000)
    nav = json.loads(page.evaluate('JSON.stringify(performance.getEntriesByType("navigation")[0])'))
    settled = net.settle(page, t0)
    return {'dom_ms': round(nav['domContentLoadedEventEnd']), 'load_ms': loaded, 'settled_ms': settled}


def _new_page(browser: Browser, cdn: Path | None) -> Page:
    ctx = browser.new_context(viewport=VIEWPORT)
    if cdn:
        ctx.route('https://cdnjs.cloudflare.com/**', _local_cdn(cdn))
    return ctx.new_page()


def frame_rates(browser: Browser, url: str, cdn: Path | None) -> dict:
    page = _new_page(browser, cdn)
    _open(page, url, Network(page))
    res = frames.measure(page)
    page.context.close()
    return res


def one_run(browser: Browser, url: str, cdn: Path | None) -> dict:
    page = _new_page(browser, cdn)
    ctx = page.context
    net = Network(page)
    run = _open(page, url, net)
    run |= {'requests': net.count, 'kb': round(net.bytes / 1024)}
    t1 = time.perf_counter()
    _move_map(page)
    run |= {'move_ms': net.settle(page, t1), 'move_requests': net.count - run['requests']}
    t2 = time.perf_counter()
    page.reload(wait_until='load')
    run['warm_reload_ms'] = net.settle(page, t2)
    ctx.close()
    return run


def measure(url: str, runs: int, cdn: Path | None) -> dict:
    """The median of `runs` runs, after one to warm up the browser and the app's file cache."""
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GPU_ARGS)
        one_run(browser, url, cdn)
        all_runs = [one_run(browser, url, cdn) for _ in range(runs)]
        moving = frame_rates(browser, url, cdn)
        browser.close()
    return {key: statistics.median(r[key] for r in all_runs) for key in MEDIANS} | {'frames': moving}
