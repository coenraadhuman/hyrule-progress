"""The app's entry point: the log first, then the page built when it changed (from source), then the app."""

from typing import Any

import pytest

from hyrule_progress import app
from hyrule_progress.core.paths import FROZEN, LOG


def test_the_log_is_set_up_before_the_page_is_built(monkeypatch: pytest.MonkeyPatch):
    done: list[Any] = []
    monkeypatch.setattr(app, 'start_log', lambda frozen, log_file: done.append(('log', frozen, log_file)))
    monkeypatch.setattr(app.webbuild, 'from_source', lambda: done.append('page'))
    monkeypatch.setattr(app.server, 'run', lambda games: done.append(sorted(games)))

    app.run()

    assert done == [('log', FROZEN, LOG), 'page', ['botw', 'totk']]
