"""One app at a time: a second launch finds the first on its port and brings it to the front. A made-up network."""

import io
import json
from typing import Any

import pytest

from hyrule_progress.core.api.guard import CSRF_HEADER
from hyrule_progress.core.paths import APP_ID
from hyrule_progress.core.running import Running


class Net:
    """urlopen: each address answers its body, or raises."""

    def __init__(self, **answers: bytes | Exception) -> None:
        self.answers = answers
        self.asked: list[tuple[Any, float]] = []

    def urlopen(self, request: Any, timeout: float) -> io.BytesIO:
        self.asked.append((request, timeout))
        url = request if isinstance(request, str) else request.full_url
        answer = self.answers[url.split('/')[-1]]
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(answer)


def running(net: Net) -> tuple[Running, list[str]]:
    opened: list[str] = []
    return Running(net.urlopen, opened.append), opened


@pytest.mark.parametrize(
    ('answer', 'found'),
    [
        (json.dumps({'app': APP_ID}).encode(), True),
        (json.dumps({'app': 'something else'}).encode(), False),
        (b'<html>', False),
        (ConnectionRefusedError('nothing there'), False),
    ],
)
def test_only_this_app_on_the_port_counts(answer: bytes | Exception, found: bool):
    net = Net(ping=answer)
    first, _ = running(net)

    assert first.on('127.0.0.1', 8788) is found
    assert net.asked[0][0] == 'http://127.0.0.1:8788/api/ping'


def test_the_first_app_is_asked_to_come_to_the_front():
    net = Net(focus=b'{"ok": true}')
    first, opened = running(net)

    first.focus(8788, 'http://localhost:8788/')

    request = net.asked[0][0]
    assert (request.full_url, request.method, request.data) == ('http://127.0.0.1:8788/api/focus', 'POST', b'{}')
    assert request.get_header(CSRF_HEADER.capitalize()) == '1'
    assert opened == []


@pytest.mark.parametrize('answer', [TimeoutError('busy'), b'not json'])
def test_a_first_app_that_doesnt_answer_is_opened_in_the_browser(answer: bytes | Exception):
    first, opened = running(Net(focus=answer))

    first.focus(8788, 'http://localhost:8788/')

    assert opened == ['http://localhost:8788/']


def test_the_real_network_and_browser():
    import urllib.request
    import webbrowser

    first = Running()

    assert (first.urlopen, first.browse) == (urllib.request.urlopen, webbrowser.open)
