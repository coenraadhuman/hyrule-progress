"""Setting a game up: finding its folder, building into its own folder, its language."""

import json
import os
import time
from pathlib import Path

import pytest
from fake_games import BrokenGame, BusyState, FakeBotW, FakeGame, FoundGame, PidGame, SyncState, config, install

from hyrule_progress.core.game import Game
from hyrule_progress.core.state import State

JOB_WAIT_S = 30


@pytest.fixture
def set_up(tmp_path: Path, games: dict[str, Game]) -> tuple[State, FakeGame]:
    """The app with BotW set up (in its PC port's language, EUde)."""
    botw = games['botw']
    assert isinstance(botw, FakeGame)
    state = SyncState(games, tmp_path / 'data')
    state.start_setup(str(install(tmp_path, 'botw')))
    return state, botw


def test_setup_shows_the_game_whose_folder_was_picked(tmp_path: Path, games: dict[str, Game]):
    data = tmp_path / 'data'
    folder = install(tmp_path, 'totk')
    state = SyncState(games, data)

    state.start_setup(str(folder))

    assert state.game.id == 'totk'
    assert config(data)['game'] == 'totk'
    assert config(data)['games']['totk']['install_dir'] == str(folder)


def test_setup_builds_into_the_games_own_folder_in_its_language(tmp_path: Path, games: dict[str, Game]):
    data = tmp_path / 'data'
    state = SyncState(games, data)

    state.start_setup(str(install(tmp_path, 'totk', {0: {'playtime': 1, 'found': 2}})))

    assets = data / 'games' / 'totk' / 'assets'
    assert json.loads((assets / 'source.json').read_text())['data_version'] == 3
    assert json.loads((assets / 'source.json').read_text())['lang'] == 'EUde'
    assert state.job['done']
    assert state.job['warning'] == 'no outfits'
    assert state.ready()


def test_a_folder_no_game_knows_is_refused(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')

    with pytest.raises(ValueError, match='not a BOTW folder'):
        state.start_setup(str(tmp_path))


def test_picking_another_language_rebuilds_in_it(set_up: tuple[State, FakeGame]):
    state, botw = set_up
    assert state.effective_lang() == 'EUde'

    state.set_lang('USen')

    assert state.effective_lang() == 'USen'
    assert [job.lang for job in botw.built] == ['EUde', 'USen']
    assert botw.built[-1].keep_tiles
    assert not state.view.needs_game_build()


def test_the_setup_page_lists_installs_of_every_game(tmp_path: Path):
    state = SyncState({'botw': FakeBotW(), 'totk': FoundGame()}, tmp_path / 'data')

    status = state.setup_status(with_candidates=True)

    assert status['game'] == {'id': 'botw', 'name': 'BOTW', 'live': False}
    assert status['candidates'] == [{'path': '/games/totk', 'ok': True, 'game_id': 'totk', 'game_name': 'TOTK'}]
    assert status['ready'] is False
    assert status['lang']['setting'] == 'auto'


def test_a_failed_build_is_reported_and_icons_are_left_out(tmp_path: Path, caplog: pytest.LogCaptureFixture):
    state = SyncState({'botw': BrokenGame()}, tmp_path / 'data')

    state.start_setup(str(install(tmp_path, 'botw')))
    state.view.build_icons(state.builder)

    assert [r.getMessage() for r in caplog.records] == ['Setting up BOTW failed', 'BOTW icons not built']
    assert all(r.exc_info for r in caplog.records)
    assert state.job['error'] == 'RuntimeError: no map in these files'
    assert not state.job['running']
    assert state.view.needs_icons()
    assert state.view.needs_game_build()


def test_setup_needs_game_files(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')

    state._setup_job({'path': str(tmp_path), 'game': False})

    assert state.job['error'] == 'RuntimeError: No BOTW game files in this folder.'


def test_nothing_changes_while_setup_runs(tmp_path: Path, games: dict[str, Game]):
    state = BusyState(games, tmp_path / 'data')
    folder = str(install(tmp_path, 'botw'))
    state.start_setup(folder)

    for change in (lambda: state.start_setup(folder), lambda: state.show_game('totk'), lambda: state.set_lang('USen')):
        with pytest.raises(ValueError, match=r'already running|busy'):
            change()


def test_rebuild_sets_up_the_same_folder_again(set_up: tuple[State, FakeGame]):
    state, botw = set_up

    state.rebuild()

    assert len(botw.built) == 2
    assert not botw.built[1].keep_tiles  # a rebuild draws the tiles again


def test_an_unknown_language_is_refused(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')

    with pytest.raises(ValueError, match='Unknown language'):
        state.set_lang('XXzz')
    state.set_lang('auto')
    assert state.view.lang_info()['setting'] == 'auto'


def test_a_fresh_app_has_nothing_to_build(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')

    state.start_upgrade()
    state.view.build_icons(state.builder)

    assert not state.view.needs_game_build()
    assert not state.view.needs_icons()
    assert state.setup_status()['job']['running'] is False
    assert 'candidates' not in state.setup_status()


def finished(state: State) -> dict:
    """The background job, once it has ended (a build in a process of its own takes a moment to start)."""
    deadline = time.monotonic() + JOB_WAIT_S
    while state.job['running'] and time.monotonic() < deadline:
        time.sleep(0.05)
    return state.job


def test_setup_runs_in_the_background(tmp_path: Path):
    state = State({'totk': FoundGame()}, tmp_path / 'data')

    state.start_setup(str(install(tmp_path, 'totk', {0: {'playtime': 1, 'found': 0}, 1: {'playtime': 2, 'found': 1}})))

    assert finished(state)['done']
    assert 'warning' not in state.job
    assert state.saves.progress(1)['found'] == 1


def test_the_app_builds_in_a_process_of_its_own_so_it_keeps_none_of_the_builds_memory(tmp_path: Path):
    state = State({'botw': PidGame()}, tmp_path / 'data')

    state.start_setup(str(install(tmp_path, 'botw')))

    assert finished(state)['done']
    assert int((state.view.assets / 'pid').read_text()) != os.getpid()


def test_the_app_draws_missing_icons_apart_too(tmp_path: Path):
    state = State({'botw': PidGame()}, tmp_path / 'data')
    state.start_setup(str(install(tmp_path, 'botw')))
    finished(state)

    state.view.build_icons(state.builder)

    assert int((state.view.assets / 'icons-pid').read_text()) != os.getpid()


def test_the_pages_hear_the_job_move_and_end_and_the_save_folder_is_followed(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')
    running: list[bool] = []
    followed: list[Path | None] = []
    state.changes.notify = lambda: running.append(state.job['running'])
    state.follow_saves = followed.append

    state.start_setup(str(install(tmp_path, 'botw', {0: {'playtime': 1, 'found': 2}})))

    assert running[0] is True
    assert running[-1] is False
    assert state.view.save_dir is not None
    assert followed[-1] == state.view.save_dir
