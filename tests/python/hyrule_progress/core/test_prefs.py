"""The page's view settings the server keeps per game: only the known ones, and not too many."""

import re
from pathlib import Path

import pytest

from hyrule_progress.core import prefs


def test_known_view_settings_are_merged_into_the_kept_ones():
    kept = prefs.merged({'tab': 'map', 'layer': 'sky'}, {'tab': 'quests', 'not_a_pref': 1})

    assert kept == {'tab': 'quests', 'layer': 'sky'}


@pytest.mark.parametrize(('values', 'message'), [(['tab'], 'must be an object'), ({'off': 'x' * 30000}, 'too large')])
def test_what_isnt_a_view_setting_is_refused(values: object, message: str):
    with pytest.raises(ValueError, match=message):
        prefs.merged({}, values)


def test_the_map_reveal_switched_off_is_kept():
    kept = prefs.merged({}, {'reveal': False})

    assert kept == {'reveal': False}


def test_the_panel_hidden_beside_the_map_is_kept():
    kept = prefs.merged({}, {'panelHidden': True})

    assert kept == {'panelHidden': True}


def test_every_setting_the_page_keeps_is_kept_by_the_app():
    """The page's persisted('<key>', ...) settings go to /api/prefs: one missing from UI_PREFS is lost on a restart."""
    page = Path(__file__).parents[4] / 'src' / 'web' / 'core'
    keys = {
        key for f in page.rglob('*.ts*') for key in re.findall(r"persisted\('(\w+)'", f.read_text(encoding='utf-8'))
    }

    assert 'tab' in keys and keys - prefs.UI_PREFS == set()
