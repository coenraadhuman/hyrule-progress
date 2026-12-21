"""The game's text languages (Pack/Bootup_<code>.pack) and which one Savage Wind is set to.

Savage Wind's savagewind.ini has `text_language = auto` or one of the game's codes (USen, EUde, JPja, ...).
`auto` follows the system's display language. The map data and quests are built in that language unless the
user picks another one in Settings.
"""

import logging
import os
from pathlib import Path

from ...core import gamelang
from ...core.gamelang import DEFAULT

__all__ = [
    'DEFAULT',
    'LANGUAGES',
    'LOCALES',
    'available',
    'from_locale',
    'game_language',
    'system_locale',
    'windows_locale',
]

LANGUAGES = {**gamelang.LANGUAGES, 'THth': 'ไทย'}
LOCALES = {**gamelang.LOCALES, 'THth': 'th-TH'}
_BRITISH = frozenset({'GB', 'IE', 'AU', 'NZ'})
LOCALE_NAME_MAX = 85  # Windows' LOCALE_NAME_MAX_LENGTH

log = logging.getLogger(__name__)


def _english(region):
    return 'EUen' if region in _BRITISH else 'USen'


def from_locale(tag):
    """'de-DE' / 'en-US' / 'ja' / 'zh-Hant' / 'es-419' / 'fr_CA' / 'USen' -> game code, or None."""
    if tag in LANGUAGES:
        return tag
    return gamelang.from_locale(tag, _english)


def windows_locale():
    """Windows' display language as a locale name ('de-DE'), or None when Windows won't say (the game text then
    falls back to English)."""
    try:
        import ctypes

        buf = ctypes.create_unicode_buffer(LOCALE_NAME_MAX)
        lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        if ctypes.windll.kernel32.LCIDToLocaleName(lcid, buf, LOCALE_NAME_MAX, 0):
            return buf.value
    except AttributeError, OSError:  # not Windows (no windll), or the call failed
        log.warning('Windows did not say its display language', exc_info=True)
    return None


def system_locale():
    """The user's display language: Windows' own, elsewhere from LC_ALL / LC_MESSAGES / LANG."""
    return windows_locale() if os.name == 'nt' else gamelang.posix_locale()


def recomp_setting(data_dir):
    """The `text_language` value in Savage Wind's savagewind.ini ('auto' or a code), or None without the file."""
    value = gamelang.ini_value(Path(data_dir) / 'savagewind.ini', 'text_language')
    return value if value is None else value or 'auto'


def game_language(data_dir):
    """The language Savage Wind shows the game text in: its setting, else the system language."""
    setting = recomp_setting(data_dir) if data_dir else None
    return (from_locale(setting) if setting and setting != 'auto' else None) or from_locale(system_locale()) or DEFAULT


def available(romfs):
    """Language codes the game files have text for."""
    return sorted(c for c in LANGUAGES if romfs.exists(f'Pack/Bootup_{c}.pack'))
