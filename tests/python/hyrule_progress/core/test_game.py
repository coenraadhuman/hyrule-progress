"""Installs across every game the app shows: the setup page's list, and whose folder the player picked."""

from pathlib import Path

from fake_games import FakeBotW, FoundGame, install

from hyrule_progress.core import game

BOTW, TOTK = FakeBotW(), FoundGame()


def test_installs_of_every_game_are_found_with_the_game_they_belong_to():
    found = game.detect_all([BOTW, TOTK])

    assert found == [{'path': '/games/totk', 'ok': True, 'game_id': 'totk', 'game_name': 'TOTK'}]


def test_a_folder_is_checked_by_the_game_it_belongs_to(tmp_path: Path):
    folder = install(tmp_path, 'totk')

    info = game.inspect_any([BOTW, TOTK], str(folder))

    assert (info['ok'], info['game_id'], info['game_name']) == (True, 'totk', 'TOTK')


def test_a_folder_no_game_knows_gets_the_first_games_notes(tmp_path: Path):
    info = game.inspect_any([BOTW, TOTK], str(tmp_path))

    assert (info['ok'], info['game_id'], info['notes']) == (False, 'botw', ['not a BOTW folder'])
