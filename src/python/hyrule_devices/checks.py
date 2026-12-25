"""What is checked on each screen. Each check gives back what it found wrong, in words; the page is left with the
panel open after `panel_opens` until `panel_closes`."""

from playwright.sync_api import Page

from .screens import Screen

FINGER_PX = 44  # Apple's smallest target for a finger; style.css sizes controls to it on a touch screen
HOLD_MS = 700  # longer than the page's half a second (map/longpress.ts)
SETTLE_MS = 500
TABS = 3
BESIDE_PX = 8  # from the screen's right edge: on the map, beside the drawer
ABOVE_SHEET = 4  # a quarter of the way down: on the map, above a sheet

SMALL_JS = """min => {
  const seen = new Map();
  for (const e of document.querySelectorAll('button, a[href], input, select, summary, [role=button]')) {
    const b = e.getBoundingClientRect(), style = getComputedStyle(e);
    if (!b.width || style.visibility === 'hidden' || (b.width >= min && b.height >= min)) continue;
    const row = e.closest('label');  // a checkbox is tapped by its row
    if (row && row.getBoundingClientRect().height >= min) continue;
    const name = e.id || e.className || e.tagName.toLowerCase();
    const words = (e.textContent || e.ariaLabel || '').trim().slice(0, 20);
    seen.set(name, `${name} "${words}" ${Math.round(b.width)} x ${Math.round(b.height)}`);
  }
  return [...seen.values()];
}"""
FOOT_BELOW_JS = """() => {
  const scrolled = [document.querySelector('#panel'), ...document.querySelectorAll('.legend, .quests')];
  for (const e of scrolled) e.scrollTop = 1e6;
  const foot = [...document.querySelectorAll('.panel-foot')].find(e => e.offsetParent);
  return foot ? Math.round(foot.getBoundingClientRect().bottom - innerHeight) : 0;
}"""
MAP_MIDDLE_JS = """(() => {
  const b = document.querySelector('#map').getBoundingClientRect();
  return [b.x + b.width / 2, b.y + b.height / 2];
})()"""


def press(page: Page, screen: Screen, selector: str) -> None:
    if screen.touch:
        page.tap(selector)
    else:
        page.click(selector)
    page.wait_for_timeout(SETTLE_MS)


def press_at(page: Page, screen: Screen, xy: tuple[int, int]) -> None:
    if screen.touch:
        page.touchscreen.tap(*xy)
    else:
        page.mouse.click(*xy)
    page.wait_for_timeout(SETTLE_MS)


def body_has(page: Page, name: str) -> bool:
    return page.evaluate('name => document.body.classList.contains(name)', name)


def overflow(page: Page, _screen: Screen) -> list[str]:
    wide = page.evaluate('document.documentElement.scrollWidth - innerWidth')
    return [f'the page is {wide} px wider than the screen'] if wide > 0 else []


def layout(page: Page, screen: Screen) -> list[str]:
    if body_has(page, 'drawer') == screen.drawer and body_has(page, 'sheet') == screen.sheet:
        return []
    return [f'the panel should be {screen.panel}']


def panel_opens(page: Page, screen: Screen) -> list[str]:
    """☰ opens the drawer; beside the map, « hides the panel and ☰ shows it again."""
    if screen.drawer:
        press(page, screen, '#panel-toggle')
        return [] if body_has(page, 'panel-open') else ['☰ does not open the drawer']
    press(page, screen, '#panel-close')
    hidden = body_has(page, 'panel-hidden')
    press(page, screen, '#panel-toggle')
    return [] if hidden and not body_has(page, 'panel-hidden') else ['« and ☰ do not hide and show the panel']


def feet_reached(page: Page, screen: Screen) -> list[str]:
    """In every tab, the controls at the bottom of the panel can be scrolled to."""
    found = []
    for tab in range(1, TABS + 1):
        press(page, screen, f'.tabs button:nth-child({tab})')
        below = page.evaluate(FOOT_BELOW_JS)
        found += [f'tab {tab}: its foot is {below} px below the screen'] if below > 0 else []
    press(page, screen, '.tabs button:nth-child(1)')
    return found


def finger_sized(page: Page, screen: Screen) -> list[str]:
    if not screen.touch:
        return []
    return [f'small to tap: {what}' for what in page.evaluate(SMALL_JS, FINGER_PX)]


def sheet_closes(page: Page, screen: Screen) -> list[str]:
    """A tap on the map above a sheet leaves it open, the map being in use; its close button closes it."""
    press_at(page, screen, (screen.width // 2, screen.height // ABOVE_SHEET))
    stayed = body_has(page, 'panel-open')
    press(page, screen, '#panel-close')
    found = [] if stayed else ['a tap on the map above the sheet closes it']
    return found + (['its close button does not close the sheet'] if body_has(page, 'panel-open') else [])


def panel_closes(page: Page, screen: Screen) -> list[str]:
    """A tap on the map beside the drawer closes it (a sheet: `sheet_closes`)."""
    if screen.sheet:
        return sheet_closes(page, screen)
    if not screen.drawer:
        return []
    press_at(page, screen, (screen.width - BESIDE_PX, screen.height // 2))
    return ['a tap beside the drawer does not close it'] if body_has(page, 'panel-open') else []


def hold_opens_menu(page: Page, screen: Screen) -> list[str]:
    """A finger held on the map opens its menu (set a target, add a marker)."""
    if not screen.touch:
        return []
    x, y = page.evaluate(MAP_MIDDLE_JS)
    touch = page.context.new_cdp_session(page)
    touch.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
    page.wait_for_timeout(HOLD_MS)
    touch.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    page.wait_for_timeout(SETTLE_MS)
    return [] if page.evaluate("!!document.querySelector('.ctx')") else ['a held finger opens no menu']


CHECKS = (overflow, layout, panel_opens, feet_reached, finger_sized, panel_closes, hold_opens_menu)
