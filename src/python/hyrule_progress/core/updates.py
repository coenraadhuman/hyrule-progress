"""Is a newer release out? Asks GitHub for the latest release of this app when it starts and then every 12 hours
(Settings -> Updates turns it off). Only compares version numbers: nothing is downloaded or installed, and nothing
about the player is sent; the page shows a notice with a link to the release."""

import json
import logging
import threading
import urllib.request

from .paths import APP_ID, VERSION

log = logging.getLogger(__name__)

REPO = 'coenraadhuman/hyrule-progress'
LATEST = f'https://api.github.com/repos/{REPO}/releases/latest'
EVERY_S = 12 * 3600
TIMEOUT_S = 10


def version_tuple(v):
    """'v1.12.0' / '2.0.1-beta.1' -> (1, 12, 0) / (2, 0, 1), to compare; None for a tag that's no version."""
    try:
        return tuple(int(x) for x in str(v).strip().lstrip('vV').split('-')[0].split('.'))
    except ValueError:
        return None


def release(answer):
    """{'version', 'url', 'name'} of GitHub's answer about a release."""
    if not isinstance(answer, dict):
        raise ValueError('GitHub answered with no release')
    tag = answer.get('tag_name') or ''
    url = answer.get('html_url') or f'https://github.com/{REPO}/releases/latest'
    return {'version': tag.lstrip('vV'), 'url': url, 'name': answer.get('name') or tag}


def tls():
    """Certificates from certifi (bundled with the app): Windows only adds a missing root certificate to its store
    when Windows itself checks a site, so Python's own check of api.github.com can fail on a PC where that root was
    never needed before ('unable to get issuer certificate')."""
    import ssl

    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def latest_release():
    """The latest release, as GitHub says. Raises OSError (offline, rate limited, GitHub down) or ValueError (an
    answer that's no release)."""
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': f'{APP_ID}/{VERSION}'}
    with urllib.request.urlopen(urllib.request.Request(LATEST, headers=headers), timeout=TIMEOUT_S, context=tls()) as r:
        return release(json.loads(r.read().decode('utf-8')))


class Threads:
    """Runs work in the background: now, or after a while (the timer it gives back can be cancelled)."""

    def now(self, work):
        threading.Thread(target=work, daemon=True).start()

    def after(self, seconds, work):
        timer = threading.Timer(seconds, work)
        timer.daemon = True
        timer.start()
        return timer


class Updates:
    """The check, its last answer and the next one planned. `fetch`: asks for the latest release (latest_release);
    `threads`: where the checks run (Threads)."""

    def __init__(self, fetch=latest_release, threads=None):
        self.fetch, self.threads = fetch, threads or Threads()
        self.lock = threading.Lock()
        self.latest = None  # {'version', 'url', 'name'} of the latest release, once known
        self.error = None
        self.timer = None

    @staticmethod
    def enabled(state):
        return state.cfg.get('update_check', True)

    def check(self):
        try:
            latest, error = self.fetch(), None
        except (OSError, ValueError) as e:  # offline, rate limited, GitHub down: try again next time
            log.warning('No answer about the latest release: %s', e)
            latest, error = None, str(e)
        with self.lock:
            self.latest, self.error = latest or self.latest, error

    def start(self, state):
        """Check now (in the background) and then every 12 hours, while checking is on."""
        if self.timer:
            self.timer.cancel()
            self.timer = None
        if self.enabled(state):
            self.threads.now(lambda: self._run(state))

    def _run(self, state):
        self.check()
        if self.enabled(state):
            self.timer = self.threads.after(EVERY_S, lambda: self._run(state))

    def status(self, state):
        with self.lock:
            latest, error = self.latest, self.error
        on = self.enabled(state)
        cur, new = version_tuple(VERSION), latest and version_tuple(latest['version'])
        return {
            'enabled': on,
            'current': VERSION,
            'latest': latest,
            'error': error,
            'newer': bool(on and cur and new and new > cur),
        }

    def set_enabled(self, state, on):
        with state.lock:
            state.cfg['update_check'] = bool(on)
            state.save()
        self.start(state)
        return self.status(state)
