"""What the app says while it runs: this app's own words from info on, other libraries' only from warnings on; with
no console (the packaged app started from the desktop) in a log file next to the data."""

import io
import logging
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from hyrule_progress.core import applog
from hyrule_progress.core.applog import start_log


@pytest.fixture(autouse=True)
def own_root(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The root and the app's logger as they were, and stdout and stderr given back, after each test."""
    root, ours = logging.getLogger(), logging.getLogger('hyrule_progress')
    kept = root.handlers[:], root.level, ours.level
    monkeypatch.setattr(sys, 'stdout', sys.stdout)
    monkeypatch.setattr(sys, 'stderr', sys.stderr)
    yield
    for handler in root.handlers[len(kept[0]) :]:
        root.removeHandler(handler)
        handler.close()
    root.setLevel(kept[1])
    ours.setLevel(kept[2])


class Console(io.StringIO):
    def isatty(self) -> bool:
        return True


def test_on_a_console_the_apps_words_and_others_warnings(monkeypatch: pytest.MonkeyPatch):
    console = Console()
    monkeypatch.setattr(sys, 'stderr', console)

    start_log(False, Path('/nowhere/app.log'))
    logging.getLogger('hyrule_progress.core.server').info('Serving')
    logging.getLogger('watchdog').info('chatter')
    logging.getLogger('granian').warning('trouble')

    lines = console.getvalue().splitlines()
    assert [line.split(' ', 2)[2] for line in lines] == [
        'INFO hyrule_progress.core.server: Serving',
        'WARNING granian: trouble',
    ]


def test_the_packaged_app_without_a_console_writes_the_log_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setattr(sys, 'stdout', None)
    log_file = tmp_path / 'data' / 'app.log'

    start_log(True, log_file)
    logging.getLogger('hyrule_progress.x').info('Serving')
    print('a library prints')

    assert sys.stderr is sys.stdout
    text = log_file.read_text(encoding='utf-8')
    assert 'INFO hyrule_progress.x: Serving' in text
    assert text.endswith('a library prints\n')


def test_the_packaged_app_on_a_console_stays_there(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setattr(sys, 'stdout', Console())

    start_log(True, tmp_path / 'app.log')

    assert not (tmp_path / 'app.log').exists()
    assert applog.FORMAT.startswith('%(asctime)s')
