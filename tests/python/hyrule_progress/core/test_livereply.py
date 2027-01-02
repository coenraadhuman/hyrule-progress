"""A PC port's answers on its control socket, read: Link's position (and the way he faces) from `pos`, the answer
to `goto`, where a teleport lands, and which port to ask; as Savage Wind and TotK Recomp speak it. Made-up answers."""

import json

import pytest

from hyrule_progress.core.livereply import LIVE_PORT, control, goto_command, goto_result, pos_result
from hyrule_progress.games.botw.install import SAVAGE_WIND
from hyrule_progress.games.totk.install import TOTK_RECOMP

UNREADABLE = {'live': False, 'in_world': False, 'reason': 'unreadable'}


def pos(place: str = 'swr:1 x=1 y=2 z=3 yaw=90 pitch=0 hour=12', **data: object) -> str:
    return json.dumps({'ok': True, 'data': {'x': 1.5, 'y': 2, 'z': '-3', 'stamina': 1, 'place': place, **data}})


def test_links_position_and_the_way_he_faces():
    assert pos_result(pos(), SAVAGE_WIND) == {
        'live': True,
        'in_world': True,
        'x': 1.5,
        'y': 2.0,
        'z': -3.0,
        'yaw': 90.0,
        'heading': 90.0,
    }
    assert pos_result(pos('swr:1 yaw=-90'), SAVAGE_WIND)['heading'] == 270.0


def test_a_yaw_that_is_missing_or_out_of_range_gives_no_heading():
    assert 'heading' not in pos_result(pos('swr:1 x=1'), SAVAGE_WIND)
    assert 'heading' not in pos_result(pos('swr:1 yaw=9000'), SAVAGE_WIND)


def test_before_a_save_is_loaded_the_game_is_not_in_the_world():
    assert pos_result(json.dumps({'ok': False, 'error': 'No world loaded'}), SAVAGE_WIND) == {
        'live': False,
        'in_world': False,
        'reason': 'not_in_world',
        'error': 'No world loaded',
    }
    assert pos_result(json.dumps({'ok': False, 'error': 'x' * 300}), SAVAGE_WIND)['error'] == 'x' * 200


@pytest.mark.parametrize(
    'line',
    [
        'not json',
        '[1, 2]',
        json.dumps({'ok': True, 'data': 'here'}),
        pos('totk:1 x=1'),  # (TotK Recomp speaks the same protocol on the same port)
        pos(x=None),
        pos(z='far'),
        pos(y=1e9),
        pos(x=float('nan')),
    ],
)
def test_anything_else_is_unreadable(line: str):
    assert pos_result(line, SAVAGE_WIND) == UNREADABLE


def test_a_missing_position_is_unreadable():
    assert pos_result(json.dumps({'ok': True, 'data': {'place': 'swr:1'}}), SAVAGE_WIND) == UNREADABLE


def test_the_port_is_the_games_setting_or_the_usual_one():
    assert control(SAVAGE_WIND, {'savagewind_control_port': 7000}).port == 7000
    assert control(TOTK_RECOMP, {'control_port': 7001}).port == 7001
    assert control(TOTK_RECOMP, {'savagewind_control_port': 7000}).port == LIVE_PORT
    for bad in (0, 70000, '7000'):
        assert control(SAVAGE_WIND, {'savagewind_control_port': bad}).port == LIVE_PORT


def test_tears_of_the_kingdom_recomps_answers():
    line = pos('totk:1 x=1.5 y=2 z=-3 yaw=-20.7', heading=200.7)

    assert pos_result(line, TOTK_RECOMP) == {
        'live': True,
        'in_world': True,
        'x': 1.5,
        'y': 2.0,
        'z': -3.0,
        'yaw': -20.7,
        'heading': pytest.approx(200.7),
    }
    assert pos_result(json.dumps({'ok': False, 'error': 'No save loaded'}), TOTK_RECOMP)['reason'] == 'not_in_world'
    assert pos_result(pos(), TOTK_RECOMP) == UNREADABLE


def test_a_teleport_lands_a_little_above_the_spot():
    assert goto_command(1, '2', 3.456) == b'goto 1.00 4.00 3.46\n'


@pytest.mark.parametrize('at', [(1, None, 3), ('a', 2, 3), (1, 2, 20000), (float('nan'), 2, 3)])
def test_no_teleport_to_a_spot_that_is_no_place(at: tuple):
    assert goto_command(*at) is None


def test_the_answer_to_a_teleport():
    assert goto_result(json.dumps({'ok': True})) == {'ok': True}
    assert goto_result(json.dumps({'ok': False, 'error': 'busy'})) == {'ok': False, 'error': 'busy'}
    assert goto_result(json.dumps({'ok': False})) == {'ok': False, 'error': 'failed'}
    assert goto_result('[]') == {'ok': False, 'error': 'failed'}
    assert goto_result('garbled') == {'ok': False, 'error': 'unreadable'}
