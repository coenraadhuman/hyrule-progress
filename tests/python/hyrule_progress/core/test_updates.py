"""Is a newer release out: the check of GitHub's latest release, its answer read into a version to compare, and the
check repeated in the background while it's on. A made-up GitHub answer and made-up threads: no network."""

import io
import json
import sys
import threading
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import pytest

from hyrule_progress.core import updates
from hyrule_progress.core.paths import VERSION
from hyrule_progress.core.updates import EVERY_S, Threads, Updates, release, version_tuple

NEWER = {'version': '999.0.0', 'url': 'https://example.org/r', 'name': 'Big one'}


def state(**cfg: Any) -> SimpleNamespace:
    saved = []
    return SimpleNamespace(cfg=cfg, lock=threading.Lock(), save=lambda: saved.append(dict(cfg)), saved=saved)


class FakeThreads:
    """Runs work now in the test's thread; keeps what is asked for later."""

    def __init__(self) -> None:
        self.later: list[tuple[float, Callable[[], None]]] = []
        self.cancelled = 0

    def now(self, work: Callable[[], None]) -> None:
        work()

    def after(self, seconds: float, work: Callable[[], None]) -> SimpleNamespace:
        self.later.append((seconds, work))
        return SimpleNamespace(cancel=self.cancel)

    def cancel(self) -> None:
        self.cancelled += 1


def updates_of(*answers: object) -> tuple[Updates, FakeThreads]:
    left: list[Any] = list(answers)

    def fetch() -> dict:
        answer = left.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    threads = FakeThreads()
    return Updates(fetch, threads), threads


def test_a_version_is_read_from_a_release_tag():
    assert version_tuple('v1.12.0') == (1, 12, 0)
    assert version_tuple('2.0.1-beta.1') == (2, 0, 1)
    assert version_tuple('nightly') is None


def test_a_release_is_read_from_githubs_answer():
    assert release({'tag_name': 'v2.0.0', 'html_url': 'https://example.org/r', 'name': 'Big one'}) == {
        'version': '2.0.0',
        'url': 'https://example.org/r',
        'name': 'Big one',
    }
    assert release({'tag_name': '2.0.0'})['name'] == '2.0.0'
    assert release({})['url'] == f'https://github.com/{updates.REPO}/releases/latest'


def test_an_answer_that_is_no_release_is_an_error():
    with pytest.raises(ValueError, match='no release'):
        release(['not', 'a', 'release'])


def test_a_newer_release_is_found_and_said():
    u, _ = updates_of(NEWER)

    u.start(state())

    assert u.status(state()) == {'enabled': True, 'current': VERSION, 'latest': NEWER, 'error': None, 'newer': True}


def test_the_running_release_or_an_older_one_is_not_newer():
    u, _ = updates_of({**NEWER, 'version': VERSION})

    u.start(state())

    assert u.status(state())['newer'] is False


def test_a_failed_check_says_why_and_keeps_what_it_knew(caplog: pytest.LogCaptureFixture):
    u, threads = updates_of(NEWER, OSError('offline'))
    u.start(state())

    threads.later[0][1]()

    assert u.status(state())['latest'] == NEWER
    assert u.status(state())['error'] == 'offline'
    assert 'offline' in caplog.text


def test_the_check_is_repeated_while_it_is_on():
    u, threads = updates_of(NEWER, NEWER)
    on = state()
    u.start(on)

    on.cfg['update_check'] = False
    threads.later[0][1]()

    assert [s for s, _ in threads.later] == [EVERY_S]  # (not again once turned off)


def test_turned_off_nothing_is_checked_or_newer():
    u, threads = updates_of()
    off = state(update_check=False)

    u.start(off)

    assert threads.later == []
    assert u.status(off)['newer'] is False


def test_turning_it_on_or_off_is_kept_and_starts_over():
    u, threads = updates_of(NEWER)
    s = state(update_check=False)

    on = u.set_enabled(s, True)
    off = u.set_enabled(s, False)

    assert s.saved == [{'update_check': True}, {'update_check': False}]
    assert (on['enabled'], off['enabled']) == (True, False)
    assert threads.cancelled == 1  # (the next check, planned while on)


def test_the_check_asks_github_for_the_latest_release(monkeypatch: pytest.MonkeyPatch):
    asked = []

    def urlopen(req: Any, timeout: float, context: object) -> io.BytesIO:
        asked.append((req.full_url, req.get_header('User-agent'), timeout))
        return io.BytesIO(json.dumps({'tag_name': 'v3.0.0'}).encode())

    monkeypatch.setattr(updates.urllib.request, 'urlopen', urlopen)

    assert updates.latest_release()['version'] == '3.0.0'
    assert asked == [(f'https://api.github.com/repos/{updates.REPO}/releases/latest', f'hyrule-progress/{VERSION}', 10)]


def test_certificates_come_from_certifi_or_else_the_system(monkeypatch: pytest.MonkeyPatch):
    assert updates.tls() is not None
    monkeypatch.setitem(sys.modules, 'certifi', None)
    assert updates.tls() is not None


def test_threads_run_work_now_and_later():
    done = threading.Event(), threading.Event()

    Threads().now(done[0].set)
    Threads().after(0.0, done[1].set)
    Threads().after(60.0, done[1].clear).cancel()

    assert done[0].wait(5) and done[1].wait(5)
