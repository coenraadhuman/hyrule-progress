"""Reading the shown game's saves: slots, progress and saves that can't be read."""

from pathlib import Path

import pytest
from fake_games import BadSave, SyncState, install

from hyrule_progress.core.game import Assets, Game
from hyrule_progress.core.saves import Saves


def test_slots_and_progress_come_from_the_games_saves(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')
    state.start_setup(str(install(tmp_path, 'totk', {0: {'playtime': 5, 'found': 2}, 1: {'playtime': 9, 'found': 1}})))

    slots = state.saves.slots()
    progress = state.saves.progress(0)

    assert [(s['slot'], s['playtime']) for s in slots] == [(0, 5), (1, 9)]
    assert (progress['found'], progress['of'], progress['slot']) == (2, 3, 0)


def test_a_save_that_stays_unreadable_is_an_error(tmp_path: Path, games: dict[str, Game], monkeypatch):
    monkeypatch.setattr('hyrule_progress.core.saves.RETRY_WAIT_S', 0)
    state = SyncState(games, tmp_path / 'data')
    state.start_setup(str(install(tmp_path, 'botw', {0: {'playtime': 5, 'broken': True}})))

    with pytest.raises(BadSave, match='could not read slot 0'):
        state.saves.progress(0)


def test_an_unreadable_slot_shows_its_error_and_isnt_the_latest(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')
    folder = install(tmp_path, 'botw', {0: {'playtime': 5, 'found': 1}})
    (folder / 'saves' / '1.sav').write_text('not json')
    state.start_setup(str(folder))

    slots = state.saves.slots()

    assert 'error' in slots[1]
    assert state.saves.latest_slot() == 0


def test_progress_is_kept_until_the_save_changes(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')
    state.start_setup(str(install(tmp_path, 'botw', {0: {'playtime': 5, 'found': 1}})))

    assert state.saves.progress(0) is state.saves.progress(0)


def test_progress_needs_a_save_folder_and_slot(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')

    with pytest.raises(ValueError, match='No save folder'):
        state.saves.progress(0)
    state.start_setup(str(install(tmp_path, 'botw')))
    with pytest.raises(ValueError, match='No save in slot 3'):
        state.saves.progress(3)
    assert state.saves.slots() == []
    assert state.saves.latest_slot() is None


def test_without_a_save_folder_there_are_no_slots(games: dict[str, Game]):
    saves = Saves(games['botw'], None, Assets())

    assert saves.slots() == []
    assert saves.latest_slot() is None


def test_the_answers_are_known_until_a_save_changes(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')
    folder = install(tmp_path, 'botw', {0: {'playtime': 5, 'found': 1}, 1: {'playtime': 9, 'found': 2}})
    state.start_setup(str(folder))
    saves = state.saves

    before = (saves.known_listing(), saves.known_progress('latest'))
    listing, progress = saves.listing(), saves.progress_of('latest')
    after = (saves.known_listing(), saves.known_progress('latest'), saves.known_progress('0'))
    (folder / 'saves' / '0.sav').write_text('{"playtime": 50, "found": 3}')
    changed = (saves.known_listing(), saves.known_progress('latest'))

    assert before == (None, None)
    assert after == (listing, progress, None)
    assert changed == (None, None)
    assert (saves.progress_of('latest') or {}).get('found') == 3


def test_a_new_save_is_a_change(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')
    folder = install(tmp_path, 'botw', {0: {'playtime': 5, 'found': 1}})
    state.start_setup(str(folder))
    state.saves.listing()

    (folder / 'saves' / '1.sav').write_text('{"playtime": 9, "found": 2}')

    assert state.saves.known_listing() is None
    assert [s['slot'] for s in state.saves.listing()['slots']] == [0, 1]


def test_progress_of_a_chosen_slot_or_none_without_a_save(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')
    folder = install(tmp_path, 'botw')
    state.start_setup(str(folder))

    assert state.saves.progress_of('') is None
    (folder / 'saves' / '2.sav').write_text('{"playtime": 9, "found": 2}')
    assert (state.saves.progress_of('2') or {}).get('slot') == 2


def test_nothing_is_known_without_a_save_folder(games: dict[str, Game]):
    saves = Saves(games['botw'], None, Assets())
    saves.listing()

    assert (saves.known_listing(), saves.known_progress('latest')) == (None, None)


def test_a_save_gone_while_looking_is_a_change(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, games: dict[str, Game]):
    folder = install(tmp_path, 'botw', {0: {'playtime': 5, 'found': 1}})
    botw = games['botw']
    saves = Saves(botw, folder / 'saves', Assets())
    saves.listing()
    listed = botw.saves

    monkeypatch.setattr(botw, 'saves', lambda found: [*listed(found), (3, found / '3.sav')])  # listed, then removed

    assert saves.known_listing() is None
