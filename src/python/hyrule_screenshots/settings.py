"""Shots of Settings: what it shows is made up, so no folder of yours is in them."""

from pathlib import Path

from playwright.sync_api import Page

from .page import SETTLE_MS, save

# BotW Progress Map in Settings, made up: found in its usual folder (no one's own path), with markers to import.
OLD_APP = {
    'available': True,
    'name': 'BotW Progress Map',
    'folder': '%LOCALAPPDATA%\\BotWProgressMap',
    'found': True,
    'markers': 12,
    'settings': False,
}


def old_apps(page: Page, out: Path) -> None:
    """Settings at the BotW Progress Map step (made up, so it shows when run from source too); the footer's game
    folder hidden."""
    page.route('**/api/oldapp', lambda route: route.fulfill(json=OLD_APP))
    page.locator('#open-settings').click()
    page.locator('#setup-foot').evaluate('el => (el.style.visibility = "hidden")')
    page.locator('#oldapp-step').scroll_into_view_if_needed()
    page.wait_for_timeout(SETTLE_MS)
    save(page, out, 'old-apps')
