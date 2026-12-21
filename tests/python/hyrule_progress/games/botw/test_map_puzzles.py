"""The map build's readings of the placed actors: where a dragon's route begins, and the strings in a parameter
file. Made-up actors."""

from hyrule_progress.games.botw.build_mapdata import _strings, dragon_starts


def test_a_dragon_route_begins_where_no_other_piece_ends():
    a, b, c = [0.0, 10.0, 0.0], [100.0, 50.0, 0.0], [200.0, 20.0, 0.0]

    assert dragon_starts([[b, c], [a, b]]) == [a]
    assert dragon_starts([[a, b], [b, a]]) == [b]  # (a loop: from its highest point)


def test_strings_in_any_nesting():
    assert list(_strings({'a': ['Horn', {'b': 'Scale', 'c': 2}], 'd': 'Claw'})) == ['Horn', 'Scale', 'Claw']
