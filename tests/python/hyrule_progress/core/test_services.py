"""Places to use on a game's map, not to find (Goddess Statues, cooking pots): placed actors picked by name, the
actors of one place made one marker, named after the place they stand in when asked."""

from hyrule_progress.core.services import Service, services

STATUE = Service(r'Statue_.*', 'statues', same=15, named=True)
POT = Service(r'Pot(OnFire)?', 'pots', same=2)


def place_of(t: list[float]) -> str:
    return f'near {t[0]:g}'


def test_actors_picked_by_name_and_one_marker_per_place():
    actors = [
        ('Statue_A', [0.0, 0.0, 0.0]),
        ('Statue_B_02', [10.0, 0.0, 0.0]),  # (the same statue: within 15 m)
        ('Pot', [100.0, 0.0, 0.0]),
        ('PotOnFire', [101.0, 0.0, 0.0]),  # (the same pot)
        ('PotOnFire', [200.0, 0.0, 0.0]),
        ('PotStand', [300.0, 0.0, 0.0]),
        ('Statue', [400.0, 0.0, 0.0]),
    ]

    found = services(actors, (STATUE, POT), place_of)

    assert found == {
        'statues': [{'position': {'x': 0, 'y': 0, 'z': 0}, 'subtitle': 'near 0'}],
        'pots': [{'position': {'x': 100, 'y': 0, 'z': 0}}, {'position': {'x': 200, 'y': 0, 'z': 0}}],
    }


def test_no_place_without_actors():
    assert services([], (STATUE, POT), place_of) == {'statues': [], 'pots': []}
