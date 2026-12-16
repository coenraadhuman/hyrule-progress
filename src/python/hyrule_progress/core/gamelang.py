"""The text languages both games have, and how a locale tag ('de-DE', 'zh-Hant', 'es-419') picks one.

Each game adds its own: the languages only it has, how its recomp stores the setting, and which English a
region gets.
"""

import os
import re

DEFAULT = 'USen'
# game code -> name shown in Settings (in that language)
LANGUAGES = {
    'USen': 'English (US)',
    'EUen': 'English (UK)',
    'USfr': 'Français (Canada)',
    'EUfr': 'Français',
    'EUde': 'Deutsch',
    'USes': 'Español (Latinoamérica)',
    'EUes': 'Español (España)',
    'EUit': 'Italiano',
    'EUnl': 'Nederlands',
    'USpt': 'Português (Brasil)',
    'EUru': 'Русский',
    'JPja': '日本語',
    'KRko': '한국어',
    'CNzh': '简体中文',
    'TWzh': '繁體中文',
}
# game code -> browser locale, for the page's own words, dates and numbers
LOCALES = {
    'USen': 'en-US',
    'EUen': 'en-GB',
    'USfr': 'fr-CA',
    'EUfr': 'fr-FR',
    'EUde': 'de-DE',
    'USes': 'es-419',
    'EUes': 'es-ES',
    'EUit': 'it-IT',
    'EUnl': 'nl-NL',
    'USpt': 'pt-BR',
    'EUru': 'ru-RU',
    'JPja': 'ja-JP',
    'KRko': 'ko-KR',
    'CNzh': 'zh-CN',
    'TWzh': 'zh-TW',
}
# Latin American Spanish locales (es-419 is the Switch's own code)
_LATAM_ES = frozenset({
    '419', 'MX', 'US', 'AR', 'CL', 'CO', 'PE', 'VE', 'EC', 'GT', 'CU',
    'BO', 'DO', 'HN', 'PY', 'SV', 'NI', 'CR', 'PR', 'PA', 'UY',
})  # fmt: skip
_TRADITIONAL_ZH = frozenset({'TW', 'HK', 'MO'})
# languages with one game code whatever the region
_ONE_CODE = {
    'de': 'EUde',
    'it': 'EUit',
    'nl': 'EUnl',
    'ru': 'EUru',
    'ja': 'JPja',
    'ko': 'KRko',
    'th': 'THth',
    'pt': 'USpt',  # the only Portuguese the games have
}
_LOCALE_VARS = ('LC_ALL', 'LC_MESSAGES', 'LANG')


def _split(tag):
    """'zh_Hant_TW' -> ('zh', 'TW', 'Hant'): language, region (2 letters or 3 digits) and script."""
    lang, *rest = (p for p in re.split(r'[-_]', tag.strip()) if p)
    region = next((p.upper() for p in rest if len(p) == 2 or (len(p) == 3 and p.isdigit())), '')
    script = next((p.title() for p in rest if len(p) == 4), '')
    return lang.lower(), region, script


def from_locale(tag, english):
    """A locale tag -> game code, or None; `english(region)` says which English code a region gets."""
    if not tag or not tag.strip():
        return None
    lang, region, script = _split(tag)
    if lang == 'en':
        return english(region)
    if lang == 'fr':
        return 'USfr' if region == 'CA' else 'EUfr'
    if lang == 'es':
        return 'USes' if region in _LATAM_ES else 'EUes'
    if lang == 'zh':
        return 'TWzh' if script == 'Hant' or region in _TRADITIONAL_ZH else 'CNzh'
    return _ONE_CODE.get(lang)


def posix_locale():
    """The user's locale from LC_ALL / LC_MESSAGES / LANG ('de_DE.UTF-8' -> 'de_DE'), or None."""
    tags = (re.split(r'[.@]', os.environ.get(var, ''))[0] for var in _LOCALE_VARS)
    return next((tag for tag in tags if tag and tag not in ('C', 'POSIX')), None)


def _ini_lines(text):
    """(section, key, value) for each `key = value` line of an ini file; sections and keys lower case."""
    section = None
    for raw in text.splitlines():
        line = re.split(r'[#;]', raw, maxsplit=1)[0].strip()
        header = re.fullmatch(r'\[(.+)\]', line)
        if header:
            section = header.group(1).strip().lower()
        elif '=' in line:
            key, value = (s.strip() for s in line.split('=', 1))
            yield section, key.lower(), value.strip('"\'')


def ini_value(path, key, section=None):
    """`key`'s value in the ini file at `path` (in `section`, or any): '' when not set, None without the file."""
    try:
        text = path.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None
    found = (v for s, k, v in _ini_lines(text) if k == key and section in (None, s))
    return next(found, '')
