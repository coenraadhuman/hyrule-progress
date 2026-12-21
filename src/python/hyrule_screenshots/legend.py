"""Shots of the legend's own settings: spoiler-free mode and the map as your towers uncovered it. Both start off (the
other shots show the whole map, nothing as a ?), so each is turned on for its shot and off again after."""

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
