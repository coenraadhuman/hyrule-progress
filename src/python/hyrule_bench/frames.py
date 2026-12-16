"""How smoothly the map moves: frames a second while dragging it and while zooming in, every marker shown (Show all),
at full speed and with the CPU slowed down four times (a slower PC). Leaflet (the original apps) or OpenLayers
(Hyrule Progress), from the same zoom."""

import statistics

from playwright.sync_api import Page

RUNS = 3
SLOW_CPU = 4
DRAG_STEPS, DRAG_DX, DRAG_DY, STEP_MS = 60, 6, 3, 16
ZOOM_MS = 700  # the zoom animation and its last frames
PAUSE_MS = 1500  # tiles and markers drawn again before the next move

# The map: Hyrule Progress's OpenLayers map from its test hook (window.hyrule), else the original apps' Leaflet map
# (their global `map`). Each snippet starts with it.
MAP_JS = 'const m = window.hyrule ? window.hyrule.map : map;'
# Counts frames from now until STOP; STOP gives frames a second over that time.
RECORD = """() => {
  window.__frames = []; window.__recording = true;
  let last = performance.now();
  const frame = now => { __frames.push(now - last); last = now; if (__recording) requestAnimationFrame(frame); };
  requestAnimationFrame(frame);
}"""
STOP = """() => {
  __recording = false;
  const gaps = __frames.slice(1);
  return 1000 * gaps.length / gaps.reduce((a, b) => a + b, 0);
}"""
START = f"""() => {{
  {MAP_JS}
  if (m.panBy) m.setView(m.getCenter(), 0, {{animate: false}});
  else m.getView().setResolution(1);
}}"""
ZOOM_IN = f"""() => {{
  {MAP_JS}
  if (m.panBy) m.zoomIn(1);
  else m.getView().animate({{resolution: m.getView().getResolution() / 2, duration: 250}});
}}"""


def _drag(page: Page) -> float:
    box = page.locator('#map').bounding_box() or {'x': 0, 'y': 0, 'width': 0, 'height': 0}
    x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    page.evaluate(RECORD)
    page.mouse.move(x, y)
    page.mouse.down()
    for i in range(DRAG_STEPS):
        page.mouse.move(x - i * DRAG_DX, y - i * DRAG_DY)
        page.wait_for_timeout(STEP_MS)
    page.mouse.up()
    return page.evaluate(STOP)


def _zoom(page: Page) -> float:
    page.evaluate(RECORD)
    page.evaluate(ZOOM_IN)
    page.wait_for_timeout(ZOOM_MS)
    return page.evaluate(STOP)


def _median_fps(page: Page) -> dict:
    runs = {'drag_fps': [], 'zoom_fps': []}
    for _ in range(RUNS):
        for key, move in (('drag_fps', _drag), ('zoom_fps', _zoom)):
            page.evaluate(START)
            page.wait_for_timeout(PAUSE_MS)
            runs[key].append(move(page))
    return {key: round(statistics.median(fps)) for key, fps in runs.items()}


def measure(page: Page) -> dict:
    """On an opened page: Show all, then the frame rates at full speed and on a slowed-down CPU."""
    page.locator('#all-on').click()
    page.wait_for_timeout(PAUSE_MS)
    res = _median_fps(page)
    page.context.new_cdp_session(page).send('Emulation.setCPUThrottlingRate', {'rate': SLOW_CPU})
    return res | {f'{key}_slow_cpu': fps for key, fps in _median_fps(page).items()}
