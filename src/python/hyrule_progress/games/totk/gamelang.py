"""The game's text languages (Mals/<code>.Product.*.sarc.zs) and which one TotK Recomp is set to.

TotK Recomp's totk.ini has `[language] lang = ...`: a Windows locale such as de-DE, or a Switch code (en-US,
ja, zh-Hant, ...); empty means the Windows locale. The map data and quests are built in that language unless
the user picks another one in Settings.
"""

import logging
import os
from pathlib import Path

from ...core import gamelang
from ...core.gamelang import DEFAULT, LANGUAGES, LOCALES

log = logging.getLogger(__name__)

__all__ = ['DEFAULT', 'LANGUAGES', 'LOCALES', 'available', 'from_locale', 'game_language', 'system_locale']
_US = frozenset({'', 'US', 'CA'})


def _english(region):
    return 'USen' if region in _US else 'EUen'


def from_locale(tag):
    """'de-DE' / 'en-US' / 'ja' / 'zh-Hant' / 'es-419' / 'fr_CA' -> game code, or None if the game doesn't have it."""
    code = gamelang.from_locale(tag, _english)
    return code if code in LANGUAGES else None


def windows_locale():
    """Windows' locale name ('de-DE'), or None when Windows won't say (the system locale then falls back)."""
    try:
        import ctypes

        buf = ctypes.create_unicode_buffer(85)
        if ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, 85):
            return buf.value
    except AttributeError, OSError:  # not Windows (no windll), or the call failed
        log.warning('Windows did not say its locale', exc_info=True)
    return None


def system_locale():
    """The user's locale: Windows' own, elsewhere from LC_ALL / LC_MESSAGES / LANG ('de_DE.UTF-8' -> 'de_DE')."""
    return windows_locale() if os.name == 'nt' else gamelang.posix_locale()


def recomp_setting(install_dir):
    """The `lang` value in TotK Recomp's totk.ini ('' when not set), or None without a totk.ini."""
    return gamelang.ini_value(Path(install_dir) / 'totk.ini', 'lang', section='language')


def game_language(install_dir):
    """The language TotK Recomp shows the game in: its totk.ini setting, else the system locale."""
    setting = recomp_setting(install_dir) if install_dir else None
    return from_locale(setting) or from_locale(system_locale()) or DEFAULT


def available(romfs):
    """Language codes the game files have text for."""
    return sorted({p.split('/')[1].split('.')[0] for p in romfs.find('Mals/')} & set(LANGUAGES))
