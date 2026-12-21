"""The phone view's listener: this PC's address on the local network, the read-only copy of the page opened on it
and closed again, whether it's on kept in the config, and the QR code that opens it. A made-up socket and listener:
no network."""

import sys
import threading
from types import SimpleNamespace
from typing import Any

import pytest

from hyrule_progress.core import lan
from hyrule_progress.core.lan import Lan, lan_ip, qr_svg

PORT = 8788
IP = '192.168.1.5'


class FakeSocket:
    def __init__(self, ip: str | None) -> None:
        self.ip, self.closed = ip, False

    def connect(self, to: tuple[str, int]) -> None:
        if self.ip is None:
            raise OSError('network unreachable')

    def getsockname(self) -> tuple[str, int]:
        return self.ip or '', 0

    def close(self) -> None:
        self.closed = True


@pytest.mark.parametrize(('ip', 'found'), [(IP, IP), ('127.0.1.1', None), ('169.254.3.4', None), (None, None)])
def test_this_pcs_address_on_the_local_network(monkeypatch: pytest.MonkeyPatch, ip: str | None, found: str | None):
    sock = FakeSocket(ip)
    monkeypatch.setattr(lan.socket, 'socket', lambda *args: sock)

    assert lan_ip() == found
    assert sock.closed


class Listener:
    """Opens a made-up server, or fails like a port already in use."""

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.opened: list[tuple[str, int]] = []
        self.stopped = threading.Event()

    def __call__(self, state: Any, ip: str, port: int) -> SimpleNamespace:
        if self.fail:
            raise OSError('address in use')
        self.opened.append((ip, port))
        return SimpleNamespace(stop=self.stopped.set)


def state(**cfg: Any) -> SimpleNamespace:
    saved = []
    return SimpleNamespace(cfg=cfg, save=lambda: saved.append(dict(cfg)), saved=saved)


def phone_view(listener: Listener, ip: str | None = IP) -> Lan:
    view = Lan(listener, lambda: ip)
    view.port = PORT
    return view


def test_turned_on_it_listens_on_the_local_network_once(caplog: pytest.LogCaptureFixture):
    caplog.set_level('INFO')
    listener = Listener()
    view = phone_view(listener)

    view.start(state())
    view.start(state())

    assert listener.opened == [(IP, PORT)]
    st = view.status()
    assert (st['enabled'], st['url'], st['error']) == (True, f'http://{IP}:{PORT}/', None)
    assert st['qr'].startswith('<svg')
    assert [r.message for r in caplog.records] == [f'Also serving http://{IP}:{PORT}/ (read-only, local network)']


def test_without_a_network_it_says_so():
    view = phone_view(Listener(), ip=None)

    view.start(state())

    assert view.status() == {'enabled': False, 'url': None, 'error': lan.NO_NETWORK}


def test_a_port_in_use_is_said():
    view = phone_view(Listener(fail=True))

    view.start(state())

    assert view.status()['error'] == f'Could not open port {PORT} on {IP}: address in use'


def test_on_and_off_is_kept_and_off_closes_the_listener():
    listener = Listener()
    view, s = phone_view(listener), state()

    view.set_enabled(s, True)
    off = view.set_enabled(s, False)

    assert s.saved == [{'lan': True}, {'lan': False}]
    assert listener.stopped.wait(5)
    assert off['enabled'] is False
    view.stop()  # (already closed: nothing to do)


def test_turning_it_on_without_a_network_keeps_it_off():
    view, s = phone_view(Listener(), ip=None), state()

    view.set_enabled(s, True)

    assert s.saved == [{'lan': False}]


def test_a_qr_code_opens_the_address():
    assert qr_svg(f'http://{IP}:{PORT}/').startswith('<svg')


def test_no_qr_code_without_segno_or_for_an_address_too_long(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    assert qr_svg('http://x/' + 'a' * 5000) is None
    monkeypatch.setitem(sys.modules, 'segno', None)
    assert qr_svg(f'http://{IP}:{PORT}/') is None
    assert caplog.text.count('No QR code') == 2
