"""Check the page on phones, tablets and a PC (screens.py), upright and sideways: no errors, nothing wider than the
screen, the panel beside the map or a drawer as it should be, its bottom in reach, controls a finger can hit and a held
finger's menu (checks.py). Run it against a running copy of the app:

    uv run --group tools python -m hyrule_devices http://localhost:8791 [<folder for a picture of each screen>]

It checks the game the app shows. As for the screenshots, the page's settings and your own markers are made up in the
browser and never written back. It ends with 1 when something is wrong."""

import sys
from pathlib import Path

from playwright.sync_api import Browser, Page, sync_playwright

from hyrule_screenshots.page import GPU_ARGS, opened

from .checks import CHECKS
from .screens import SCREENS, Screen


def opened_on(browser: Browser, base: str, screen: Screen, errors: list[str]) -> Page:
    context = browser.new_context(viewport=screen.viewport, is_mobile=screen.touch, has_touch=screen.touch)
    page = context.new_page()
    page.on('pageerror', lambda e: errors.append(f'page error: {e}'))
    return opened(page, base + '/')


def checked(browser: Browser, base: str, screen: Screen, shots: Path | None) -> list[str]:
    """What is wrong on `screen`, with a picture of it in `shots` (its panel open) if given."""
    errors: list[str] = []
    page = opened_on(browser, base, screen, errors)
    found = []
    for check in CHECKS:
        found += check(page, screen)
        if shots and check.__name__ == 'finger_sized':
            page.screenshot(path=shots / f'{screen.name.replace(" ", "_")}.png')
    page.context.close()
    return errors + found


def report(screen: Screen, found: list[str]) -> None:
    print(f'{"✗" if found else "✓"} {screen}')
    for what in found:
        print(f'    {what}')


def main() -> int:
    base = sys.argv[1].rstrip('/')
    shots = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GPU_ARGS)
        wrong = 0
        for screen in SCREENS:
            found = checked(browser, base, screen, shots)
            report(screen, found)
            wrong += bool(found)
    print(f'{len(SCREENS) - wrong} of {len(SCREENS)} screens fine')
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main())
