"""Shots of the legend's own settings: spoiler-free mode, the map as your towers uncovered it and the Depths as your
Lightroots light them. They start off (the other shots show the whole map, nothing as a ?), so each is turned on for
its shot and off again after."""

from pathlib import Path

from playwright.sync_api import Page

from .page import go, save

SETTINGS = (('mystery', 'spoiler_free', 1), ('reveal', 'map_reveal', 0))  # (checkbox id, shot, zoom)


def setting_shots(page: Page, out: Path) -> None:
    """Each setting on, framed around Link at its zoom: <shot>.webp."""
    for box, shot, zoom in SETTINGS:
        page.locator(f'#{box}').check()
        go(page, 'hyrule.link()', zoom)
        save(page, out, shot)
        page.locator(f'#{box}').uncheck()


LIT_AROUND_LINK = 2200  # metres: the Lightroots lit for the Depths shot, made up in the browser like the settings
LIGHT_JS = """(near) => { const s = hyrule.state, link = hyrule.fromXY(hyrule.link());
  const lit = s.data.value.lightroots.map((o) => Math.hypot(o.position.x - link.x, o.position.z - link.z) < near);
  const p = s.progress.value; s.progress.value = { ...p, mtime: p.mtime + 1, done: { ...p.done, lightroot: lit } }; }"""


def depths_shot(page: Page, out: Path) -> None:
    """The Depths lit around the Lightroots near Link, the save's own put back after: depths_reveal.webp."""
    saved = page.evaluate('hyrule.state.progress.value')
    page.locator('#layers button[data-layer=depths]').click()
    page.locator('#reveal').check()
    page.evaluate(LIGHT_JS, LIT_AROUND_LINK)
    go(page, 'hyrule.link()', -0.4)
    save(page, out, 'depths_reveal')
    page.locator('#reveal').uncheck()
    page.evaluate('(p) => { hyrule.state.progress.value = p; }', saved)
    page.locator('#layers button[data-layer=surface]').click()
