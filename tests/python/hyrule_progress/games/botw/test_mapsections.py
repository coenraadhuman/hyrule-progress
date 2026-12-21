"""Breath of the Wild's map as placed in its files: the points along a rail, and which actors' signals lead to which.
Made-up actors."""

from botw_world import actor

from hyrule_progress.games.botw.mapsections import Links, base, rail_points

HERE = [0.0, 0.0, 0.0]


def pos(x: float) -> dict[str, float]:
    return {'x': x, 'y': 0, 'z': 0}


def point(x: float, *control: list[float]) -> dict:
    p: dict = {'Translate': [x, 0.0, 0.0]}
    if control:
        p['ControlPoints'] = list(control)
    return p


def test_rail_points_straight_closed_and_curved():
    assert rail_points({'RailPoints': [point(0)]}) is None
    assert rail_points({'RailPoints': [point(0), point(8)]}) == [pos(0), pos(8)]
    assert rail_points({'RailPoints': [point(0), point(8)], 'IsClosed': True}) == [pos(0), pos(8), pos(0)]
    curve = {'RailType': 'Bezier', 'RailPoints': [point(0, HERE, HERE), point(8, HERE, HERE)]}
    assert rail_points(curve, per=2) == [pos(0), pos(4), pos(8)]


def test_signals_lead_through_the_logic_tags_to_an_actor():
    target = actor('Npc_HiddenKorokGround', 1, HERE)
    tag = actor('LinkTagAnd', 2, HERE, links=((1, 'Create'),))
    rock = actor('Obj_LiftRock_01', 3, HERE, links=((2, 'Basic'),))
    observer = actor('ActorObserverTag', 4, HERE, links=((2, 'Basic'),), ActorName='Item_Fruit_A_01')
    respawn = actor('Obj_Plant_IvyBurn_A_01', 5, HERE, links=((1, 'CopyWaitRevival'),))
    links = Links([target, tag, rock, observer, respawn])

    actors, watched = links.sources(1)

    assert [o['HashId'] for o in actors] == [3]
    assert watched == {'Item_Fruit_A'}
    assert links.by_hash[2] is tag
    assert links.into[1] == [(tag, 'Create'), (respawn, 'CopyWaitRevival')]


def test_an_actor_name_without_the_number_of_its_copy():
    assert base('Obj_Plant_Korok_A_01') == 'Obj_Plant_Korok_A'
    assert base(None) == ''
