"""Breath of the Wild's dragons: where a dragon's route begins, the ground it rises from, and the strings in its AI
program that name its drop tables. Made-up routes and actors."""

from botw_world import actor

from hyrule_progress.games.botw.dragons import Ground, _strings, dragon_starts


def test_a_dragon_route_begins_where_no_other_piece_ends():
    a, b, c = [0.0, 10.0, 0.0], [100.0, 50.0, 0.0], [200.0, 20.0, 0.0]

    assert dragon_starts([[b, c], [a, b]]) == [a]
    assert dragon_starts([[a, b], [b, a]]) == [b]  # (a loop: from its highest point)


def test_strings_in_any_nesting():
    assert list(_strings({'a': ['Horn', {'b': 'Scale', 'c': 2}], 'd': 'Claw'})) == ['Horn', 'Scale', 'Claw']


def test_the_ground_is_the_nearest_actor_at_or_below_a_spot():
    ground = Ground(
        [
            actor('Rock', 1, [10.0, 40.0, 0.0]),
            actor('Lake', 2, [30.0, 20.0, 0.0]),
            actor('Cloud', 3, [1.0, 90.0, 0.0]),  # (above it)
            actor('Enemy_Dragon_Fire', 4, [0.0, -500.0, 0.0]),  # (parked under the map)
            actor('Tag', 5, None),
        ]
    )

    assert ground([0.0, 50.0, 0.0]) == 40.0
    assert ground([5000.0, 70.0, 0.0]) == 70.0  # (nothing near: its own height)
