"""The phone view: an optional, read-only copy of the page for phones and tablets on the same network (Settings ->
Open on your phone). A second listener on this PC's address on the local network, with a handler that only allows
reading (and, when the player allows it, changing markers: core/api/guard.py)."""

import logging
import socket
import threading

log = logging.getLogger(__name__)

PROBE = ('10.255.255.255', 1)  # any address off this PC: connecting a UDP socket picks the way out, sends nothing
NOT_LAN = ('127.', '169.254.')  # loopback, and the address a PC gives itself without a network
NO_NETWORK = 'No network connection found. Connect this PC to your Wi-Fi or network first.'


def lan_ip():
    """This PC's address on the local network (the one with the default route), or None."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(PROBE)
        ip = s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()
    return None if ip.startswith(NOT_LAN) else ip


def qr_svg(url):
    """A QR code that opens `url`, as inline SVG; None when it can't be made (logged)."""
    try:
        import segno

        return segno.make(url, error='m').svg_inline(scale=5, border=2, dark='#000', light='#fff')
    except (ImportError, ValueError) as e:  # no segno in this build, or more than a QR code holds
        log.warning('No QR code for %s: %s', url, e)
        return None


class Lan:
    """The phone view's listener, opened and closed from Settings. `listener(state, ip, port)` opens a started
    server; `find_ip` gives this PC's address on the local network (lan_ip). `port`: the app's, set at start-up."""

    def __init__(self, listener, find_ip=lan_ip):
        self.listener, self.find_ip = listener, find_ip
        self.port = 0
        self.srv = self.url = self.error = None

    def start(self, state):
        if self.srv:
            return
        ip = self.find_ip()
        if not ip:
            self.error = NO_NETWORK
            return
        try:
            srv = self.listener(state, ip, self.port)
        except OSError as e:
            self.error = f'Could not open port {self.port} on {ip}: {e}'
            return
        self.srv, self.url, self.error = srv, f'http://{ip}:{self.port}/', None
        log.info('Also serving %s (read-only, local network)', self.url)

    def stop(self):
        if self.srv:
            srv, self.srv, self.url = self.srv, None, None
            threading.Thread(target=srv.stop, daemon=True).start()

    def set_enabled(self, state, enabled):
        self.start(state) if enabled else self.stop()
        state.cfg['lan'] = bool(enabled and self.srv)
        state.save()
        return self.status()

    def status(self):
        st = {'enabled': bool(self.srv), 'url': self.url, 'error': self.error}
        qr = qr_svg(self.url) if self.url else None
        return st | {'qr': qr} if qr else st
