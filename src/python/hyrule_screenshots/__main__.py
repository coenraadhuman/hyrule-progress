"""Take the docs' screenshots (docs/screenshots/, CLAUDE.md: Screenshots) from a running copy of the app.

Run it against a scratch copy with data built from your own game files and a real save, never the repository:

    uv run --group tools python -m hyrule_screenshots http://localhost:8806 docs/screenshots

It switches the copy to each game in turn (as Settings -> Game does). The page starts as a new player's would: its
settings and your own markers are made up in the browser and never written back. Every shot is framed around where
Link last saved, so the script names nothing from the game."""

import json
import sys
from pathlib import Path

from playwright.sync_api import Browser, Page, sync_playwright

from .page import GPU_ARGS, MINE_JS, SETTLE_MS, TO_TARGET_JS, api, click, go, open_page, save, screen_xy, set_language

SHOT_LANGUAGE = 'TWzh'  # the language shot: Traditional Chinese, the one players asked for
SEARCH_FOR = 'Tower'  # the app's own word for a kind of place, typed into the search box
SERVICES = ('goddess_statue', 'cooking_pot')  # the legend's Services rows, by their icon (and category key)
MARKER_TITLE = 'Farm spot: swift carrots'
MARKER_NOTE = 'A field of them by the stable.'
# Your own markers already on the map in the marker shot: made up, at these offsets from Link (map pixels).
MINE = [
    {'id': 'shot1', 'dx': -90, 'dy': 40, 'color': 'blue', 'icon': 'ore', 'title': 'Ore deposits'},
    {'id': 'shot2', 'dx': 70, 'dy': -60, 'color': 'green', 'icon': 'mushroom', 'title': 'Hylian shrooms'},
    {'id': 'shot3', 'dx': -40, 'dy': -95, 'color': 'purple', 'icon': 'question', 'title': 'Come back later'},
]


def popup_on(page: Page, key: str, zoom: float, layer: str = '') -> None:
    """The nearest not-found `key` to Link, its popup open."""
    xy = go(page, f'hyrule.nearest({json.dumps(key)}, {json.dumps(layer or None)} ?? undefined)', zoom)
    click(page, xy)
    stacked = page.locator('.stack-popup details summary')
    if stacked.count():  # others on the same spot: the list, with this one (the first row) open
        stacked.first.click()
        page.wait_for_timeout(800)


def add_marker(page: Page) -> None:
    """Right-click next to Link, Add a marker, and fill the form in."""
    page.evaluate(MINE_JS, MINE)
    link = go(page, 'hyrule.link()', 2)
    click(page, link, 'right')
    page.locator('.mine-new').click()
    page.locator('.mine-form input[name=title]').fill(MARKER_TITLE)
    page.locator('.mine-form textarea[name=note]').fill(MARKER_NOTE)
    page.locator('.mine-form [data-color=orange]').click()
    page.locator('.mine-form [data-icon=plant]').click()
    page.locator('#legend .mine-place').scroll_into_view_if_needed()


def search(page: Page) -> None:
    """Type into the search box: the places it suggests drop down over the panel."""
    go(page, 'hyrule.link()', 1)
    page.locator('#search').fill(SEARCH_FOR)
    page.locator('#search-hits').wait_for()


def target_spot(page: Page) -> None:
    """Right-click a spot away from Link and set it as the target."""
    link = go(page, 'hyrule.link()', 1)
    x, y = screen_xy(page, link)
    page.mouse.click(x + 420, y - 160, button='right')
    page.locator('.ctx .tgt-btn').click()
    page.evaluate(TO_TARGET_JS)
    page.wait_for_timeout(SETTLE_MS)


def botw(page: Page, out: Path) -> None:
    popup_on(page, 'shrine', 2.5)
    save(page, out, 'map')
    page.evaluate('hyrule.closePopup()')
    go(page, '[750, -750]', -0.4)
    save(page, out, 'overview')
    popup_on(page, 'dragon', 2)
    save(page, out, 'dragons')
    search(page)
    save(page, out, 'search')
    page.locator('#search').press('Escape')
    page.locator('#search').fill('')
    page.locator('#mystery').check()
    go(page, 'hyrule.link()', 1)
    save(page, out, 'spoiler_free')
    page.locator('#mystery').uncheck()
    add_marker(page)
    save(page, out, 'markers')
    page.locator('.mine-cancel').click()
    target_spot(page)
    save(page, out, 'target')
    page.locator('#target-clear').click()
    tabs(page, out, '')


def tabs(page: Page, out: Path, prefix: str) -> None:
    """The Quests and Outfits tabs, the first one in the list open and shown on the map."""
    for tab, modes in (('quests', '#qmode'), ('outfits', '#omode')):
        page.locator(f'#tabs button[data-tab={tab}]').click()
        rows = page.locator(f'#{tab} .quest .t')
        if not rows.count():  # nothing in the first filter: all of them
            page.locator(f'{modes} button').last.click()
        rows.first.click()
        goto = page.locator(f'#{tab} .quest.open .goto')
        if goto.count():
            goto.first.click()
        page.wait_for_timeout(SETTLE_MS)
        save(page, out, prefix + tab)
    page.locator('#tabs button[data-tab=map]').click()


def totk(page: Page, out: Path) -> None:
    popup_on(page, 'shrine', 2.5)
    save(page, out, 'totk_map')
    for layer, key in (('sky', 'shrine'), ('depths', 'lightroot')):
        page.locator(f'#layers button[data-layer={layer}]').click()
        popup_on(page, key, 1, layer)
        save(page, out, f'totk_{layer}')
    page.locator('#layers button[data-layer=surface]').click()
    layer_shot(page, out, SERVICES, 'stables_services')
    layer_shot(page, out, ('hinox',), 'totk_bosses')
    tabs(page, out, 'totk_')


def layer_shot(page: Page, out: Path, icons: tuple[str, ...], name: str) -> None:
    """Layers that start off turned on in the legend, the popup of the first one's nearest to Link open; off again
    after."""
    toggle_rows(page, icons)
    popup_on(page, icons[0], 3)
    save(page, out, name)
    page.evaluate('hyrule.closePopup()')
    toggle_rows(page, icons)


def toggle_rows(page: Page, icons: tuple[str, ...]) -> None:
    """Click the legend's rows with these icons: shown ones are hidden, hidden ones shown."""
    for icon in icons:
        page.locator(f'#legend button.cat:has(img[src*={icon}])').click()


def languages(browser: Browser, base: str, out: Path) -> None:
    """The app and the map in another language, a shrine's popup open; the language set back after. Each game has its
    own language setting: Breath of the Wild is shown first, so it is the one changed."""
    api(base, '/api/games/show', {'id': 'botw'})
    was = set_language(base, SHOT_LANGUAGE)
    try:
        page = open_page(browser, base, 'botw')
        popup_on(page, 'shrine', 2.5)
        save(page, out, 'languages')
    finally:
        set_language(base, was)


def main(base: str, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GPU_ARGS)
        for game, shots in (('botw', botw), ('totk', totk)):
            print(game)
            shots(open_page(browser, base, game), out)
        languages(browser, base, out)
        browser.close()


if __name__ == '__main__':
    main(sys.argv[1].rstrip('/'), Path(sys.argv[2]))
