"""The page's own words in every language the games have: each translation has every English word (and the plural
forms its language needs), and keeps the English text's {placeholders} and markup, so the page never shows a raw key,
an unfilled number or a broken link."""

import json
import re
from pathlib import Path

import pytest

from hyrule_progress.core.gamelang import LANGUAGES
from hyrule_progress.core.i18n import I18N_PARENT

WEB = Path(__file__).resolve().parents[4] / 'src' / 'web'
# the core's words, and each game's own on top of them
FOLDERS = [WEB / 'core' / 'i18n', *sorted((WEB / 'games').glob('*/i18n'))]
SOURCE = 'USen'
FULL = sorted(set(LANGUAGES) - {SOURCE} - set(I18N_PARENT))  # a file of their own with every word
PARTIAL = sorted(set(I18N_PARENT) - {'EUen'})  # a few words over the language they fall back to
PLURAL_FORMS = frozenset({'zero', 'one', 'two', 'few', 'many', 'other'})
PLACEHOLDER = re.compile(r'\{(\w+)\}')
TAG = re.compile(r'</?([a-z]+)')


def flat(d: dict, prefix: str = '') -> dict[str, str]:
    """Every word by its key; the nested tables (server messages, map data labels) as 'table/English text'."""
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out |= flat(v, f'{prefix}{k}/')
        elif not k.startswith('_'):
            out[prefix + k] = v
    return out


def words(folder: Path, code: str) -> dict[str, str]:
    path = folder / f'{code}.json'
    return flat(json.loads(path.read_text(encoding='utf-8'))) if path.exists() else {}


def english_of(key: str, english: dict[str, str]) -> str | None:
    """The English a key translates: its own, or for a plural form English doesn't have ('.few') its '.other'."""
    if key in english:
        return english[key]
    base, _, form = key.rpartition('.')
    return english.get(f'{base}.other') if form in PLURAL_FORMS else None


def shape(text: str) -> tuple[list[str], list[str]]:
    return sorted(set(PLACEHOLDER.findall(text))), sorted(TAG.findall(text))


def name(p: Path) -> str:
    return str(p.relative_to(WEB))


@pytest.mark.parametrize('folder', FOLDERS, ids=name)
@pytest.mark.parametrize('code', FULL)
def test_every_english_word_has_a_translation(folder: Path, code: str):
    english, translated = words(folder, SOURCE), words(folder, code)

    missing = sorted(set(english) - set(translated))
    unknown = sorted(k for k in translated if english_of(k, english) is None)

    assert (missing, unknown) == ([], [])


@pytest.mark.parametrize('folder', FOLDERS, ids=name)
@pytest.mark.parametrize('code', FULL + PARTIAL)
def test_translations_keep_the_placeholders_and_markup(folder: Path, code: str):
    english = words(folder, SOURCE)

    changed = [k for k, v in words(folder, code).items() if shape(v) != shape(english_of(k, english) or '')]

    assert changed == []


@pytest.mark.parametrize('code', PARTIAL)
def test_a_regional_language_falls_back_to_one_with_every_word(code: str):
    assert I18N_PARENT[code] in FULL


# names and the short labels on controls (legend rows, groups, summary, tabs, filters, buttons, headings); sentences,
# hints, statuses and tooltips keep normal casing
LABEL = re.compile(
    r'^(?:(?:cat|one|group|sum|qs|qsum|osum|qcat|tab|layer|oslot|data)\.\w+|mine\.(?:color|icon)\.\w+'
    r'|(?:mode|qmode|omode)\.(?!aria$)\w+|legend\.(?:showAll|hideAll|names|spoilers)|(?:mystery|reveal|hints|loot|notStarted|armor)\.toggle|mystery\.label'
    r'|quests\.(?:targets|starts|secrets)|goto\.\w+|target\.(?:set|clear|spot)|tp\.(?:here|start)'
    r'|mine\.(?:group|legend|add|untitled|kind|edit|delete|save|cancel|title|note|color|icon)'
    r'|setup\.(?:title|step1|step2|go|useFolder|retry|rebuild|browse)|share\.(?:title|on|stop)|mini\.button'
    r'|openBrowser|quit|game\.(?:play|choose|chip\.\w+)|update\.(?:title|get|skip)|oldapp\.(?:import|export)'
    r'|quest\.(?:inProgress|completed|mainNotStarted)|(?:games|lang|live)\.title|outfit\.(?:bonus|howTo|upgrades)|slot\.(?:label|latest|slot)|settings|close)$'
)
# the small words a title leaves in lower case, as the game does (Trail of the Master Sword)
MINOR = re.compile(r'a|an|the|and|or|but|nor|of|in|on|at|to|by|for|from|with|as|per|into')
FIRST_LETTER = re.compile(r'[^\W\d_]')


def title_cased(text: str) -> bool:
    """Every word with a capital, the small ones between the first and the last in lower case (Turn On, Show on Map);
    numbers and {placeholders} as they are."""
    split = text.split()
    for i, word in enumerate(split):
        letter = FIRST_LETTER.search(word)
        if not letter or '{' in word[: letter.start()]:
            continue
        minor = 0 < i < len(split) - 1 and MINOR.fullmatch(word.lower()) is not None
        if letter.group().isupper() == minor:
            return False
    return True


def test_english_names_and_labels_are_cased_as_the_game_writes_names():
    labels = {f'{name(f)}:{k}': v for f in FOLDERS for k, v in words(f, SOURCE).items() if LABEL.match(k)}

    assert sorted(k for k, v in labels.items() if not title_cased(v)) == []
