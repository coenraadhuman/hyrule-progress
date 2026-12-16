"""What the page is sent over its WebSocket: only what changed since the last message, for what it watches."""

from pathlib import Path

from api_client import FakeLive, LiveBotW, make

from hyrule_progress.core.api.push import LIVE_S, Watch
from hyrule_progress.core.game import Game

SLOTS = {0: {'playtime': 5, 'found': 2}, 1: {'playtime': 9, 'found': 1}}


def kinds(messages: list[dict]) -> list[str]:
    return [m['type'] for m in messages]


def watching(tmp_path: Path, games: dict[str, Game], slots: dict | None = SLOTS):
    app = make(tmp_path, games)
    folder = app.set_up(slots=slots)
    return app, folder, Watch(app.state)


def test_first_the_job_the_slots_and_the_latest_progress_then_nothing(tmp_path: Path, games: dict[str, Game]):
    app, _, watch = watching(tmp_path, games)

    first, again = watch.changes(), watch.changes()

    assert kinds(first) == ['job', 'slots', 'progress']
    assert first[2]['slot'] == app.state.saves.latest_slot()
    assert [s['slot'] for s in first[1]['slots']] == [0, 1]
    assert again == []


def test_a_new_save_sends_the_slots_and_the_progress(tmp_path: Path, games: dict[str, Game]):
    _, folder, watch = watching(tmp_path, games, {0: {'playtime': 5, 'found': 1}})
    watch.changes()

    (folder / 'saves' / '0.sav').write_text('{"playtime": 60, "found": 3}')
    changed = watch.changes()

    assert kinds(changed) == ['slots', 'progress']
    assert (changed[0]['slots'][0]['playtime'], changed[1]['found']) == (60, 3)


def test_choosing_a_slot_sends_its_progress(tmp_path: Path, games: dict[str, Game]):
    _, _, watch = watching(tmp_path, games)
    watch.changes()

    watch.ask('{"slot": 0}')
    chosen = watch.changes()

    assert kinds(chosen) == ['progress']
    assert (chosen[0]['slot'], chosen[0]['found']) == (0, 2)


def test_a_message_that_isnt_a_watch_is_ignored(tmp_path: Path, games: dict[str, Game]):
    _, _, watch = watching(tmp_path, games)
    watch.changes()

    for junk in ('not json', '[1]', '{"slot": {"a": 1}}', '{"live": "yes"}'):
        watch.ask(junk)

    assert (watch.slot, watch.live) == ('latest', False)
    assert watch.changes() == []


def test_links_position_while_watched_in_a_live_game(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, {**games, 'botw': LiveBotW()})
    app.set_up(slots=SLOTS)
    live = FakeLive()
    app.state.live = live
    watch = Watch(app.state)
    watch.changes()

    unwatched = watch.changes()
    watch.ask('{"live": true}')
    first, still = watch.changes(), watch.changes()
    live.x = 9.0
    moved = watch.changes()

    assert unwatched == []
    assert first == [{'type': 'live', 'live': True, 'x': 1.0, 'y': 2.0, 'z': 3.0}]
    assert still == []
    assert moved[0]['x'] == 9.0


def test_watching_again_sends_where_link_is_though_he_hasnt_moved(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, {**games, 'botw': LiveBotW()})
    app.set_up(slots=SLOTS)
    app.state.live = FakeLive()
    watch = Watch(app.state)
    watch.ask('{"live": true}')
    watch.changes()

    watch.ask('{"live": false}')
    watch.ask('{"live": true}')
    again = watch.changes()

    assert kinds(again) == ['live']


def test_no_live_position_in_a_game_without_one(tmp_path: Path, games: dict[str, Game]):
    _, _, watch = watching(tmp_path, games)
    watch.changes()

    watch.ask('{"live": true}')

    assert watch.changes() == []
    assert watch.interval() is None


def test_only_a_watched_live_game_is_checked_on_a_timer(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, {**games, 'botw': LiveBotW()})
    watch = Watch(app.state)

    before = watch.interval()
    watch.ask('{"live": true}')

    assert (before, watch.interval()) == (None, LIVE_S)  # (else only when told of a change)


def test_before_setup_the_page_is_told_once(tmp_path: Path, games: dict[str, Game]):
    watch = Watch(make(tmp_path, games).state)

    first, again = watch.changes(), watch.changes()

    assert kinds(first) == ['job', 'setup']
    assert again == []


def test_the_setup_job_as_it_goes(tmp_path: Path, games: dict[str, Game]):
    app, _, watch = watching(tmp_path, games)
    watch.changes()

    app.state.job = {**app.state.job, 'running': True, 'progress': 0.5, 'message': 'Drawing'}
    going = watch.changes()

    assert going == [{'type': 'job', **app.state.job}]


def test_a_save_that_cant_be_read_is_said_once_until_it_can(tmp_path: Path, games: dict[str, Game], monkeypatch):
    monkeypatch.setattr('hyrule_progress.core.saves.RETRY_WAIT_S', 0)
    _, folder, watch = watching(tmp_path, games, {0: {'playtime': 5, 'found': 1}})
    watch.changes()
    (folder / 'saves' / '0.sav').write_text('{"playtime": 6, "broken": true}')

    broken, again = watch.changes(), watch.changes()
    (folder / 'saves' / '0.sav').write_text('{"playtime": 7, "found": 4}')
    mended = watch.changes()

    assert kinds(broken) == ['slots', 'error']
    assert 'could not read slot 0' in broken[1]['error']
    assert again == []
    assert kinds(mended) == ['slots', 'progress']


def test_no_readable_save_yet(tmp_path: Path, games: dict[str, Game]):
    _, _, watch = watching(tmp_path, games, slots=None)

    first = watch.changes()

    assert kinds(first) == ['job', 'slots', 'error']
    assert first[2]['error'] == 'no readable save yet'


def test_watching_starts_as_the_page_says(tmp_path: Path, games: dict[str, Game]):
    _, _, watch = watching(tmp_path, games)

    watch.start({'slot': '1', 'live': '1'})

    assert (watch.slot, watch.live) == ('1', True)


def test_a_new_job_is_sent_even_when_it_ends_as_the_last_one_did(tmp_path: Path, games: dict[str, Game]):
    app, _, watch = watching(tmp_path, games)
    watch.changes()

    app.state.job = dict(app.state.job)  # (a rebuild that finished before the next check, with the same result)
    again = watch.changes()

    assert kinds(again) == ['job']


def test_the_progress_comes_again_once_a_passing_error_has_gone(tmp_path: Path, games: dict[str, Game], monkeypatch):
    app, _, watch = watching(tmp_path, games)
    watch.changes()
    saves = app.state.saves

    with monkeypatch.context() as m:  # (a save removed as it was listed)
        m.setattr(saves, 'known_listing', lambda: None)
        m.setattr(saves, 'listing', lambda: (_ for _ in ()).throw(OSError('gone')))
        broken = watch.changes()
    mended = watch.changes()

    assert kinds(broken) == ['error']
    assert kinds(mended) == ['progress']
