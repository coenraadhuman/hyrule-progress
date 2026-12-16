"""Shared pytest fixtures.

Tests never use the game's files or anyone's saves, and never write game data into the repository: build what a
test needs (a small save, a few placed actors) in `tmp_path` from made-up values.
"""

import json
from pathlib import Path

import pytest
from fake_games import FakeBotW, FakeTotK

from hyrule_progress.core.game import Game


@pytest.fixture
def games() -> dict[str, Game]:
    """A BotW and a TotK, made up."""
    return {'botw': FakeBotW(), 'totk': FakeTotK()}


@pytest.fixture(autouse=True)
def page(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The built page, made up: what bun builds into core/web (never built before the tests run, as in CI, and
    never read by them when it is). Tests that need certain words write them into its i18n/."""
    web = tmp_path_factory.mktemp('web')
    (web / 'index.html').write_text('<!DOCTYPE html><html><title>Hyrule Progress</title></html>')
    (web / 'app.js').write_text('// the page')
    (web / 'app.css').write_text('/* the page */')
    (web / 'i18n').mkdir()
    (web / 'i18n' / 'USen.json').write_text(json.dumps({'tab.map': 'Map'}))
    for module in ('hyrule_progress.core.i18n', 'hyrule_progress.core.api.files'):
        monkeypatch.setattr(f'{module}.WEB', web)
    return web
