"""One app at a time: a second launch finds the first on its port and brings it to the front instead."""

import json
import urllib.request
import webbrowser

from .api.guard import CSRF_HEADER
from .paths import APP_ID

PING_TIMEOUT_S = 1.5  # this app answers at once; something else on the port may not answer at all
FOCUS_TIMEOUT_S = 3.0


class Running:
    """Asks the app on a port (urlopen: urllib's, or a made-up one); browse opens a page in the browser."""

    def __init__(self, urlopen=urllib.request.urlopen, browse=webbrowser.open):
        self.urlopen = urlopen
        self.browse = browse

    def on(self, host: str, port: int) -> bool:
        """This app (not something else) answers on the port."""
        try:
            with self.urlopen(f'http://{host}:{port}/api/ping', timeout=PING_TIMEOUT_S) as r:
                return json.loads(r.read()).get('app') == APP_ID
        except OSError, ValueError:  # nothing there, or not this app
            return False

    def focus(self, port: int, url: str) -> None:
        """Bring the app on the port to the front; when it doesn't answer, open its page in the browser."""
        request = urllib.request.Request(
            f'http://127.0.0.1:{port}/api/focus',
            data=b'{}',
            method='POST',
            headers={CSRF_HEADER: '1', 'Content-Type': 'application/json'},
        )
        try:
            with self.urlopen(request, timeout=FOCUS_TIMEOUT_S) as r:
                json.loads(r.read())
        except OSError, ValueError:  # busy, or an older version: its page in the browser instead
            self.browse(url)
