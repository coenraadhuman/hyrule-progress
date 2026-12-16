"""The page's own words (built from src/web: core/web/i18n/<code>.json, and each game's core/web/games/<id>/i18n), for
/api/i18n."""

import json

from .paths import WEB, WINDOWS

# The page's own words (i18n/<code>.json). A language without its own file, or a key it doesn't have,
# falls back along this chain and finally to English (USen), the source.
I18N_PARENT = {'EUen': 'USen', 'USfr': 'EUfr', 'USes': 'EUes'}


def ui_strings(lang, game):
    """The page's words in `lang`: the core's (i18n/) with the game's own on top (games/<id>/i18n/)."""
    chain = [lang]
    while chain[-1] != game.default_lang:
        chain.append(I18N_PARENT.get(chain[-1], game.default_lang))
    out = {}
    for code in reversed(chain):
        for folder in (WEB, game.web):
            _merge_words(out, folder / 'i18n' / f'{code}.json')
    if not WINDOWS:
        out = _platform_strings(out, game)
    return {'lang': lang, 'locale': game.locales.get(lang, 'en-US'), 'strings': out}


def _merge_words(out, path):
    try:
        d = json.loads(path.read_text(encoding='utf-8'))
    except OSError, ValueError:
        return
    for k, v in d.items():
        if isinstance(v, dict):  # nested tables: messages from the server, labels in the map data
            out[k] = {**out.get(k, {}), **v}
        elif not k.startswith('_'):
            out[k] = v


def _platform_strings(strings, game):
    """The texts are written for Windows. Elsewhere they name this system's game binary (also in the keys
    of the `server` table, which are this app's own English messages), and the Windows firewall prompt becomes
    the firewall hint (`share.firewall.linux`), on its own and inside `lan.note`."""

    def fix(s):
        return game.platform_text(s)

    out = {}
    for k, v in strings.items():
        if isinstance(v, dict):
            out[k] = {fix(a): (fix(b) if isinstance(b, str) else b) for a, b in v.items()}
        else:
            out[k] = fix(v) if isinstance(v, str) else v
    prompt, hint = out.get('share.firewall'), out.get('share.firewall.linux')
    if isinstance(prompt, str) and isinstance(hint, str):
        if isinstance(out.get('lan.note'), str):
            out['lan.note'] = out['lan.note'].replace(prompt, hint)
        out['share.firewall'] = hint
    return out
