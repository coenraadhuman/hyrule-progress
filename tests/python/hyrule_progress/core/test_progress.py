"""What both games read the same way out of a save: Link's position, and the levels of each outfit piece."""

import pytest

from hyrule_progress.core import progress

OUTFITS = [
    {
        'pieces': [
            {'id': 'hood', 'levels': [{'flag': 1, 'actor': 'Hood'}, {'flag': 2, 'actor': 'Hood_1'}]},
            {'id': 'boots', 'levels': [{'flag': 3, 'actor': 'Boots'}, {'flag': None, 'actor': 'Boots_1'}]},
            {'id': 'mask', 'levels': [{'flag': 4, 'actor': 'Mask'}]},
        ]
    }
]


def test_a_position_on_the_map_is_rounded():
    assert progress.position(1234.56, 150.04, -987.65) == {'x': 1234.6, 'y': 150.0, 'z': -987.6}


@pytest.mark.parametrize('xyz', [(0, 0, 0), (25000.0, 10.0, 10.0), (10.0, 10.0, float('nan'))])
def test_no_position_when_unset_or_off_the_map(xyz):
    assert progress.position(*xyz) is None


def test_a_piece_is_at_the_best_level_ever_had_or_carried():
    had = {1, 2, 3}.__contains__  # hood: both levels had; boots: the first; mask: never

    levels = progress.outfit_levels(OUTFITS, had, carried={'Hood', 'Boots_1'})

    assert levels == {'hood': [1, 0], 'boots': [1, 1], 'mask': [-1, -1]}
