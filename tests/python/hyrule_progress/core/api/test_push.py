"""The page's WebSocket (/ws): what it is sent as it connects and as it asks, and who may open one."""

from pathlib import Path

import pytest
from api_client import make
from starlette.websockets import WebSocketDisconnect

from hyrule_progress.core.game import Game

SAME_SITE = {'origin': 'http://testserver'}
SLOTS = {0: {'playtime': 5, 'found': 2}, 1: {'playtime': 9, 'found': 1}}


def test_connecting_sends_the_job_the_slots_and_the_progress(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up(slots=SLOTS)

    with app.local.websocket_connect('/ws', headers=SAME_SITE) as ws:
        first = [ws.receive_json() for _ in range(3)]

    assert [m['type'] for m in first] == ['job', 'slots', 'progress']


def test_asking_for_a_slot_sends_its_progress_at_once(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up(slots=SLOTS)

    with app.local.websocket_connect('/ws', headers=SAME_SITE) as ws:
        [ws.receive_json() for _ in range(3)]
        ws.send_text('{"slot": "0"}')
        chosen = ws.receive_json()

    assert (chosen['type'], chosen['slot']) == ('progress', 0)


def test_the_address_says_what_it_watches_first(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up(slots=SLOTS)
    other = 0 if app.state.saves.latest_slot() == 1 else 1

    with app.local.websocket_connect(f'/ws?slot={other}', headers=SAME_SITE) as ws:
        first = [ws.receive_json() for _ in range(3)]

    assert first[2]['slot'] == other


def test_a_new_save_is_sent_without_asking(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    folder = app.set_up(slots={0: {'playtime': 5, 'found': 1}})

    with app.local.websocket_connect('/ws', headers=SAME_SITE) as ws:
        [ws.receive_json() for _ in range(3)]
        (folder / 'saves' / '0.sav').write_text('{"playtime": 60, "found": 3}')
        app.state.changes.notify()  # (what the save folder's watch does, core/changes.py)
        changed = [ws.receive_json() for _ in range(2)]

    assert [m['type'] for m in changed] == ['slots', 'progress']
    assert changed[1]['found'] == 3


def test_a_phone_watches_too(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up(slots=SLOTS)

    with app.remote.websocket_connect('/ws', headers=SAME_SITE) as ws:
        first = [ws.receive_json() for _ in range(3)]

    assert first[2]['type'] == 'progress'


@pytest.mark.parametrize('headers', [{'origin': 'https://elsewhere.example'}, {}])
def test_other_websites_cant_open_one(tmp_path: Path, games: dict[str, Game], headers: dict):
    app = make(tmp_path, games)

    with pytest.raises(WebSocketDisconnect) as refused, app.local.websocket_connect('/ws', headers=headers) as ws:
        ws.receive_json()

    assert refused.value.code == 1008
