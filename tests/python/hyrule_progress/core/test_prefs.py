"""The page's view settings the server keeps per game: only the known ones, and not too many."""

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
