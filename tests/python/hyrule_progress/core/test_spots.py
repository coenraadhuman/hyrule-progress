"""Spots on a game's map: a place however the game files write it, as map_data.json has it, and distances."""

import pytest

from hyrule_progress.core.spots import dist, nearest, point, pos

AT = {'x': 1.234, 'y': 5.678, 'z': -9.876}


@pytest.mark.parametrize(
    'place',
    [
        [1.234, 5.678, -9.876],
        (1.234, 5.678, -9.876),
        {'X': 1.234, 'Y': 5.678, 'Z': -9.876},
        {'x': 1.234, 'y': 5.678, 'z': -9.876},
    ],
)
def test_a_place_however_the_files_write_it(place: object):
    assert pos(place) == {'x': 1.23, 'y': 5.68, 'z': -9.88}
    assert point(place) == [1.2, 5.7, -9.9]


def test_a_place_without_a_height_is_on_the_ground():
    assert point({'X': 1.0, 'Z': 2.0}) == [1.0, 0.0, 2.0]


def test_the_distance_between_two_places():
    assert dist([0, 0, 0], [3, 4, 12]) == 13


def test_the_nearest_place_and_how_near_it_must_be():
    places = [[10, 0, 0], [3, 0, 0], [-5, 0, 0]]

    assert nearest(places, [0, 0, 0]) == [3, 0, 0]
    assert nearest(places, [0, 0, 0], within=3) == [3, 0, 0]
    assert nearest(places, [0, 0, 0], within=2) is None
    assert nearest([], [0, 0, 0]) is None
