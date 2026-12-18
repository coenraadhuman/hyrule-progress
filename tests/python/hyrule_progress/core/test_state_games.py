"""Switching between games, the game list, old configs and the view settings kept per game."""

import json
from pathlib import Path

import pytest
from fake_games import FakeGame, SyncState, config, install

from hyrule_progress.core import prefs
from hyrule_progress.core.game import Game


def test_switching_shows_the_other_games_install_and_data(tmp_path: Path, games: dict[str, Game]):
    data = tmp_path / 'data'
    state = SyncState(games, data)
    state.start_setup(str(install(tmp_path, 'botw')))
    totk = install(tmp_path, 'totk')
    state.start_setup(str(totk))
    state.show_game('botw')

    state.show_game('totk')

    assert state.install is not None
    assert state.install['path'] == str(totk)
    assert state.view.assets == data / 'games' / 'totk' / 'assets'
    assert state.view.markers == data / 'games' / 'totk' / 'markers.json'
    assert config(data)['game'] == 'totk'


def test_switching_to_an_unknown_game_is_refused(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')

    with pytest.raises(ValueError, match='Unknown game'):
        state.show_game('zelda2')


def test_the_game_list_says_which_are_set_up(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')
    state.start_setup(str(install(tmp_path, 'totk')))

    assert state.game_list() == [
        {'id': 'botw', 'name': 'BOTW', 'set_up': False, 'shown': False},
        {'id': 'totk', 'name': 'TOTK', 'set_up': True, 'shown': True},
    ]


def test_an_old_botw_config_still_finds_its_install(tmp_path: Path, games: dict[str, Game]):
    data = tmp_path / 'data'
    data.mkdir()
    folder = install(tmp_path, 'botw')
    (data / 'config.json').write_text(json.dumps({'install_dir': str(folder), 'lan': True}))

    state = SyncState(games, data)

    assert state.game.id == 'botw'
    assert state.install is not None
    assert state.install['path'] == str(folder)
    assert state.cfg['lan'] is True


def test_an_old_botw_config_is_saved_in_the_new_form(tmp_path: Path, games: dict[str, Game]):
    data = tmp_path / 'data'
    data.mkdir()
    (data / 'config.json').write_text(json.dumps({'install_dir': '/games/savagewind', 'lan': True}))

    SyncState(games, data)

    assert config(data) == {'game': 'botw', 'games': {'botw': {'install_dir': '/games/savagewind'}}, 'lan': True}


def test_view_settings_are_kept_per_game(tmp_path: Path, games: dict[str, Game]):
    data = tmp_path / 'data'
    state = SyncState(games, data)

    kept = prefs.keep(state, {'tab': 'quests', 'not_a_pref': 1})
    prefs.keep_one(state, 'mini', [1, 2, 3, 4])

    assert kept == {'tab': 'quests'}
    assert config(data)['games']['botw']['ui'] == {'tab': 'quests', 'mini': [1, 2, 3, 4]}
    with pytest.raises(ValueError, match='object'):
        prefs.keep(state, ['tab'])
    with pytest.raises(ValueError, match='too large'):
        prefs.keep(state, {'off': 'x' * 30000})


def test_another_device_can_look_at_a_game_this_pc_doesnt_show(tmp_path: Path, games: dict[str, Game]):
    data = tmp_path / 'data'
    state = SyncState(games, data)
    botw = install(tmp_path, 'botw')
    state.start_setup(str(botw))
    state.start_setup(str(install(tmp_path, 'totk')))

    view = state.view_for('botw')

    assert view.install is not None
    assert (view.game.id, view.install['path'], view.markers) == ('botw', str(botw), data / 'games/botw/markers.json')
    assert view.ready()
    assert (state.game.id, config(data)['game']) == ('totk', 'totk')


def test_an_unknown_game_or_none_is_the_one_shown(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')

    assert state.view_for('zelda2') is state.view_for(None) is state.view


def test_showing_a_game_shows_the_view_other_devices_look_at(tmp_path: Path, games: dict[str, Game]):
    state = SyncState(games, tmp_path / 'data')
    view = state.view_for('totk')

    state.show_game('totk')

    assert state.view is view


def test_switching_to_a_game_built_by_an_older_version_rebuilds_it(
    tmp_path: Path, games: dict[str, Game], monkeypatch: pytest.MonkeyPatch
):
    botw = games['botw']
    assert isinstance(botw, FakeGame)
    state = SyncState(games, tmp_path / 'data')
    state.start_setup(str(install(tmp_path, 'botw')))
    state.start_setup(str(install(tmp_path, 'totk')))
    monkeypatch.setattr(type(botw), 'data_version', botw.data_version + 1)  # (an app update: BotW's data is old)

    state.show_game('botw')

    assert len(botw.built) == 2
    assert botw.built[-1].keep_tiles
    assert not state.view.needs_game_build()
