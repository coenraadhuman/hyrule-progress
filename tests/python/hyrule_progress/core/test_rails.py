"""Points along a rail, the paths the games lay down for what moves: straight or along Bezier curves."""

from hyrule_progress.core.rails import along, route


def test_too_short_a_rail_has_no_points():
    assert along([([0, 0, 0], None, None)]) is None


def test_straight_from_point_to_point_and_a_closed_rail_ends_where_it_starts():
    points = [([0, 0, 0], None, None), ([8, 0, 0], None, None)]

    assert along(points) == [[0, 0, 0], [8, 0, 0]]
    assert along(points, closed=True) == [[0, 0, 0], [8, 0, 0], [0, 0, 0]]


def test_a_curve_follows_its_control_points():
    points = [([0, 0, 0], None, [0, 0, 4]), ([8, 0, 0], [8, 0, 4], None)]

    assert along(points, per=2) == [[0, 0, 0], [4, 0, 3], [8, 0, 0]]


def test_a_route_is_drawn_from_its_points_on_the_ground_map():
    assert route([[1.4, 50, 2.6], {'x': 8, 'y': 900, 'z': -3.5}]) == [[1, 3], [8, -4]]
