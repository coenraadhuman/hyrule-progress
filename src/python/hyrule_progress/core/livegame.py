"""Link's position right now, from a running PC port's local control socket (127.0.0.1): Savage Wind started with
SAVAGEWIND_CONTROL=<port>, or TotK Recomp with its connection for map apps on. Text in, one JSON line out
(core/livereply.py reads it). Savage Wind's port also takes developer commands: the poller only ever sends `pos`,
which only reads, and teleport() sends `goto` when the person asks for it on this PC (a Teleport button;
/api/teleport refuses other devices like every POST). TotK Recomp's has no `goto`."""

import socket
import threading
import time

from .livereply import Control, goto_command, goto_result, pos_result

HOST = '127.0.0.1'
REQUEST = b'pos\n'  # the one command the poller sends
LIVE_POLL_S = 0.25  # four times a second while the game answers
LIVE_STALE_S = 2.0  # no good answer for this long: not live any more
LIVE_IDLE_S = 6.0  # stop asking the game when no page has asked /api/live for this long
LIVE_TIMEOUT_S = 1.5  # connect and reply timeout; a reply normally comes within one frame
TELEPORT_TIMEOUT_S = 5.0  # `goto` answers once it has started the move
FIRST_BACKOFF_S, MAX_BACKOFF_S = 1.0, 10.0  # while the game isn't there: try again after 1, 2, 4 ... 10 s
MIN_WAIT_S = 0.02
CHUNK, MAX_LINE = 4096, 65536
MISSING = {'live': False, 'in_world': False, 'reason': 'missing'}
STALE = {'live': False, 'in_world': False, 'reason': 'stale'}
NOT_RUNNING = {'ok': False, 'error': 'not_running'}  # (its control socket is off, or it isn't running)
NO_TELEPORT = {'ok': False, 'error': 'no teleport'}  # (a port with no `goto`)
BAD_POSITION = {'ok': False, 'error': 'bad position'}


class NoLine(Exception):
    """The game closed the connection before a whole answer, or sent more than an answer holds."""


class Clock:
    """Time, for the poller: how long since, the time of day of a position, and waiting."""

    monotonic = staticmethod(time.monotonic)
    sleep = staticmethod(time.sleep)

    @staticmethod
    def now_ms():
        return round(time.time() * 1000)


def connect_local(port, timeout):
    return socket.create_connection((HOST, port), timeout=timeout)


def _closed(conn):
    if conn is not None:
        conn.close()


class LineReader:
    """One connection to the game: a command sent, its one-line answer read (what came after it is kept for the
    next one)."""

    def __init__(self, sock, clock):
        self.sock, self.clock, self.buf = sock, clock, b''

    def ask(self, command, timeout):
        self.sock.sendall(command)
        deadline = self.clock.monotonic() + timeout
        while b'\n' not in self.buf:
            self._read(deadline)
        line, self.buf = self.buf.split(b'\n', 1)
        return line.decode('utf-8', 'replace')

    def _read(self, deadline):
        left = deadline - self.clock.monotonic()
        if left <= 0:
            raise TimeoutError('no answer')
        if len(self.buf) > MAX_LINE:
            raise NoLine('answer too long')
        self.sock.settimeout(left)
        chunk = self.sock.recv(CHUNK)
        if not chunk:
            raise NoLine('closed')
        self.buf += chunk

    def close(self):
        self.sock.close()


class LiveGame:
    """A thread asks four times a second while a page wants the live position (its WebSocket or /api/live asks) and
    nothing at all otherwise; while the game isn't there it tries again after 1, 2, 4 ... up to 10 seconds. A
    connection that stops answering is closed and opened anew. `connect(port, timeout)`: a socket to the game."""

    def __init__(self, control: Control, connect=connect_local, clock=None):
        self.port, self.speaks = control.port, control.speaks
        self.connect, self.clock = connect, clock or Clock()
        self.lock = threading.Lock()
        self.wanted = 0.0  # monotonic time of the last /api/live
        self.result = dict(MISSING)
        self.good_at = 0.0  # monotonic time of the last position
        self.seq = 0
        self.thread = None

    def status(self):
        """The /api/live answer; starts the poller when it isn't running."""
        with self.lock:
            self.wanted = self.clock.monotonic()
            if not (self.thread and self.thread.is_alive()):
                self.thread = threading.Thread(target=self.watch, name='live-pos', daemon=True)
                self.thread.start()
            return self._shown() | {'port': self.port}

    def _shown(self):
        if not self.result.get('live'):
            return dict(self.result)
        age = self.clock.monotonic() - self.good_at
        return dict(STALE) if age > LIVE_STALE_S else self.result | {'age_ms': round(age * 1000)}

    def teleport(self, x, y, z):
        """Move Link to x y z with Savage Wind's `goto` (it waits for the ground there to load, a few seconds). Its
        own connection, so the poller's answers don't mix with this one."""
        if not self.speaks.teleports:
            return NO_TELEPORT
        command = goto_command(x, y, z)
        return BAD_POSITION if command is None else self._goto(command)

    def _goto(self, command):
        try:
            conn = LineReader(self.connect(self.port, TELEPORT_TIMEOUT_S), self.clock)
        except OSError:
            return NOT_RUNNING
        try:
            return goto_result(conn.ask(command, TELEPORT_TIMEOUT_S))
        except NoLine:
            return {'ok': False, 'error': 'unreadable'}
        except OSError:  # timed out
            return NOT_RUNNING
        finally:
            conn.close()

    def watch(self):
        """The poller: asks the game until no page has asked for LIVE_IDLE_S."""
        conn, backoff = None, FIRST_BACKOFF_S
        try:
            while not self._idle():
                conn, wait, backoff = self._poll(conn, backoff)
                self.clock.sleep(max(wait, MIN_WAIT_S))
        finally:
            _closed(conn)

    def _poll(self, conn, backoff):
        """One question: (the connection to keep, how long to wait, the next back-off)."""
        started = self.clock.monotonic()
        try:
            conn = conn or LineReader(self.connect(self.port, LIVE_TIMEOUT_S), self.clock)
            self._set(pos_result(conn.ask(REQUEST, LIVE_TIMEOUT_S), self.speaks))
        except OSError, NoLine:  # refused (game not running or its control socket off), timed out, closed
            _closed(conn)
            self._set(dict(MISSING))
            return None, backoff, min(backoff * 2, MAX_BACKOFF_S)
        return conn, LIVE_POLL_S - (self.clock.monotonic() - started), FIRST_BACKOFF_S

    def _idle(self):
        with self.lock:
            if self.clock.monotonic() - self.wanted <= LIVE_IDLE_S:
                return False
            self.thread = None  # (status() starts a new one)
            self.result = dict(MISSING)
            return True

    def _set(self, r):
        with self.lock:
            if r.get('live'):
                self.seq += 1
                r |= {'seq': self.seq, 't': self.clock.now_ms()}
                self.good_at = self.clock.monotonic()
            elif self._last_stands(r):
                return
            self.result = r

    def _last_stands(self, r):
        """One bad poll: the last position stands until it is stale."""
        bad = r.get('reason') in ('missing', 'unreadable')
        return bad and self.result.get('live') and self.clock.monotonic() - self.good_at < LIVE_STALE_S
