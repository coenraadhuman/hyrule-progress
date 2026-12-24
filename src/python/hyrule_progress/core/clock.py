"""The computer's own date and time format, for the page's dates and times whatever language the game text is in.

Windows keeps it as the user's regional format; elsewhere it is LC_ALL, else LC_TIME, else LANG ('en_GB.UTF-8').
"""

import logging
import os
import re

log = logging.getLogger(__name__)

_TIME_VARS = ('LC_ALL', 'LC_TIME', 'LANG')
_LOCALE_NAME_MAX = 85
_BROWSER_TAG = re.compile(r'[a-z]{2,3}(-[A-Z][a-z]{3})?(-([A-Z]{2}|\d{3}))?')


def windows_locale():
    """Windows' locale name ('de-DE'), or None when Windows won't say."""
    try:
        import ctypes

        buf = ctypes.create_unicode_buffer(_LOCALE_NAME_MAX)
        if ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, _LOCALE_NAME_MAX):
            return buf.value
    except AttributeError, OSError:  # not Windows (no windll), or the call failed
        log.warning('Windows did not say its locale', exc_info=True)
    return None


def _posix_time_locale():
    names = (re.split(r'[.@]', os.environ.get(var, ''))[0] for var in _TIME_VARS)
    return next((name for name in names if name and name not in ('C', 'POSIX')), None)


def clock_locale():
    """The computer's date format as a browser locale ('en-GB', 'zh-Hant-TW', 'es-419'), or None when it doesn't say
    one a browser reads."""
    name = windows_locale() if os.name == 'nt' else _posix_time_locale()
    tag = (name or '').replace('_', '-')
    return tag if _BROWSER_TAG.fullmatch(tag) else None
