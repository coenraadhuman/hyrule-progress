"""Link's position right now, asked of a running PC port (Savage Wind, TotK Recomp) on its control port while a page
wants it, and a teleport. A made-up game (its socket and its answers) and a made-up clock: no network, no waiting."""

import pytest
from botw_live import PORT, FakeSocket, Game, pos

from hyrule_progress.core import livegame
from hyrule_progress.core.livegame import MISSING, Clock, LiveGame, connect_local
from hyrule_progress.games.botw.game import BotW
from hyrule_progress.games.totk.game import TotK
from hyrule_progress.games.totk.install import TOTK_RECOMP


@pytest.fixture(autouse=True)
def no_threads(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The poller doesn't start on its own: the tests run it (watch) themselves."""
    started = []

    class Thread:
        def __init__(self, target: object, name: str, daemon: bool) -> None:
            self.name = name

        def start(self) -> None:
            started.append(self.name)

        def is_alive(self) -> bool:
            return True

    monkeypatch.setattr(livegame.threading, 'Thread', Thread)
    return started


def test_asking_starts_the_poller_once(no_threads: list[str]):
    game = Game()

    first, second = game.live.status(), game.live.status()

    assert first == second == MISSING | {'port': PORT}
    assert no_threads == ['live-pos']


def test_a_position_stands_through_one_bad_answer_until_it_is_stale():
    game = Game()
    game.sockets = [FakeSocket(pos(1.0), game.look())]
    game.live.status()

    game.live.watch()

    assert game.seen == [
        {'live': True, 'in_world': True, 'x': 1.0, 'y': 2.0, 'z': 3.0, 'seq': 1, 't': 5000, 'age_ms': 250, 'port': PORT}
    ]
    assert game.clock.sleeps == [0.25, 1.0, 2.0, 4.0]  # (then 6 s without a page asking: it stops)
    assert game.live.status() == MISSING | {'port': PORT}


def test_a_position_too_old_is_stale():
    game = Game()
    game.sockets = [FakeSocket(pos(1.0), game.look(later_s=3.0))]
    game.live.status()

    game.live.watch()

    assert game.seen == [{'live': False, 'in_world': False, 'reason': 'stale', 'port': PORT}]


def test_answers_split_over_reads_or_two_in_one():
    game = Game()
    first, second = pos(1.0), pos(2.0)
    sock = FakeSocket(first[:10], first[10:] + second, game.look())
    game.sockets = [sock]
    game.live.status()

    game.live.watch()

    assert sock.sent == [b'pos\n'] * 3
    assert (game.seen[0]['x'], game.seen[0]['seq']) == (2.0, 2)
    assert sock.closed


def test_no_answer_in_time_or_one_too_long_starts_a_new_connection():
    game = Game()

    def slow() -> bytes:
        game.clock.t += 2.0
        return b'{"ok"'

    slow_game, chatty_game = FakeSocket(slow), FakeSocket(b'x' * 70000)
    game.sockets = [slow_game, chatty_game, FakeSocket(pos(3.0), game.look())]
    game.live.status()

    game.live.watch()

    assert slow_game.closed and chatty_game.closed
    assert set(game.connected) == {(PORT, livegame.LIVE_TIMEOUT_S)}
    assert game.seen[0]['x'] == 3.0


def test_a_teleport_lands_link_a_little_above_the_spot():
    sock = FakeSocket(b'{"ok": true}\n')
    game = Game(sock)

    assert game.live.teleport(1, 2, 3) == {'ok': True}
    assert sock.sent == [b'goto 1.00 4.00 3.00\n']
    assert sock.closed
    assert game.connected == [(PORT, livegame.TELEPORT_TIMEOUT_S)]


@pytest.mark.parametrize(
    ('sockets', 'error'),
    [
        ((), 'not_running'),
        ((FakeSocket(TimeoutError('slow')),), 'not_running'),
        ((FakeSocket(b'{"ok"'),), 'unreadable'),
        ((FakeSocket(b'{"ok": false, "error": "busy"}\n'),), 'busy'),
    ],
)
def test_a_teleport_that_fails_says_why(sockets: tuple[FakeSocket, ...], error: str):
    assert Game(*sockets).live.teleport(1, 2, 3) == {'ok': False, 'error': error}


def test_no_teleport_to_a_spot_that_is_no_place():
    game = Game()

    assert game.live.teleport(1, None, 3) == {'ok': False, 'error': 'bad position'}
    assert game.connected == []


def test_a_port_with_no_goto_teleports_nowhere():
    game = Game(FakeSocket(b'{"ok": true}\n'), speaks=TOTK_RECOMP)

    assert game.live.teleport(1, 2, 3) == {'ok': False, 'error': 'no teleport'}
    assert game.connected == []


def test_the_real_clock_and_connection(monkeypatch: pytest.MonkeyPatch):
    asked = []
    monkeypatch.setattr(livegame.socket, 'create_connection', lambda to, timeout: asked.append((to, timeout)))
    clock = Clock()

    connect_local(PORT, 1.5)
    clock.sleep(0)

    assert asked == [(('127.0.0.1', PORT), 1.5)]
    assert clock.monotonic() > 0 and clock.now_ms() > 0


def test_breath_of_the_wild_follows_link_on_savage_winds_control_port():
    live = BotW().live_position({'savagewind_control_port': 7778})

    assert isinstance(live, LiveGame)
    assert live.port == 7778


def test_tears_of_the_kingdom_follows_link_on_totk_recomps_control_port():
    game = Game(speaks=TOTK_RECOMP)
    game.sockets = [FakeSocket(pos(1.0).replace(b'swr:', b'totk:'), game.look())]
    game.live.status()

    game.live.watch()

    assert game.seen[0]['x'] == 1.0
    live = TotK().live_position({'control_port': 7779})
    assert isinstance(live, LiveGame)
    assert live.port == 7779
