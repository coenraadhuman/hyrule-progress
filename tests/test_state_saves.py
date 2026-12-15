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
