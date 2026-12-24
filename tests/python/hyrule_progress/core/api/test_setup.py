"""Setting the app up from the page: finding the game folder, building, the games shown and the language."""

from pathlib import Path

import pytest
from api_client import make
from fake_games import FakeGame, install

from hyrule_progress.core.api import setup
from hyrule_progress.core.game import Game
from hyrule_progress.core.paths import VERSION


def test_before_setup_the_page_shows_the_setup_screen(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    st = app.local.get('/api/setup').json()

    assert (st['ready'], st['game']['id'], st['install']) == (False, 'botw', None)
    assert 'candidates' not in st


def test_setup_says_where_the_data_is_kept_and_the_apps_version(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    st = app.local.get('/api/setup').json()

    assert st['data_dir'] == str(app.state.data)
    assert st['portable'] is False
    assert st['version'] == VERSION


def test_a_scan_lists_the_installs_found(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    st = app.local.get('/api/setup?scan=1').json()

    assert st['candidates'] == []


def test_a_phone_sees_the_setup_without_folder_paths(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up(slots={0: {'playtime': 5, 'found': 1}})

    st = app.remote.get('/api/setup').json()

    assert st['remote'] is True
    assert st['ready'] is True
    assert st['game'] == {'id': 'botw', 'name': 'BOTW', 'live': False}
    assert 'install' not in st
    assert str(tmp_path) not in str(st)


def test_checking_a_folder_says_whether_it_is_the_game(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    good = app.post('/api/setup/check', {'path': str(install(tmp_path, 'botw'))}).json()
    bad = app.post('/api/setup/check', {'path': str(tmp_path)}).json()

    assert (good['ok'], bad['ok']) == (True, False)


def test_applying_a_folder_sets_the_app_up(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.post('/api/setup/apply', {'path': str(install(tmp_path, 'botw'))})

    assert r.json()['ok'] is True
    assert app.local.get('/api/setup').json()['ready'] is True


def test_a_rebuild_before_setup_is_refused(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.post('/api/setup/rebuild')

    assert r.status_code == 400
    assert 'Set up the app first' in r.json()['error']


def test_a_rebuild_builds_again(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up()

    r = app.post('/api/setup/rebuild')

    botw = games['botw']
    assert isinstance(botw, FakeGame)
    assert r.json() == {'ok': True}
    assert len(botw.built) == 2


def test_browsing_opens_the_folder_window_at_the_set_up_folder(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    folder = app.set_up()
    app.calls.pick = str(folder)

    r = app.post('/api/setup/browse').json()

    assert app.calls.picked == [(str(folder), games['botw'].exe)]
    assert (r['path'], r['info']['ok']) == (str(folder), True)


def test_browsing_starts_where_the_page_asks(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    r = app.post('/api/setup/browse', {'initial': '/games'}).json()

    assert app.calls.picked == [('/games', games['botw'].exe)]
    assert r == {'path': None, 'info': None}


def test_the_games_and_showing_another(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    before = app.local.get('/api/games').json()['games']
    shown = app.post('/api/games/show', {'id': 'totk'}).json()

    assert [g['id'] for g in before] == ['botw', 'totk']
    assert shown['ok'] is True
    assert app.state.game.id == 'totk'


def test_the_pages_words_in_the_chosen_language(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    chosen = app.post('/api/lang', {'lang': 'EUde'}).json()
    words = app.local.get('/api/i18n').json()

    assert chosen['ok'] is True
    assert (words['lang'], words['locale']) == ('EUde', 'de-DE')
    assert words['strings']


def test_the_page_on_this_computer_shows_dates_as_the_computer_does(
    tmp_path: Path, games: dict[str, Game], monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(setup, 'clock_locale', lambda: 'en-GB')
    app = make(tmp_path, games)

    assert app.local.get('/api/i18n').json()['clock'] == 'en-GB'


def test_a_phone_on_the_network_shows_dates_as_the_phone_does(
    tmp_path: Path, games: dict[str, Game], monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(setup, 'clock_locale', lambda: 'en-GB')
    app = make(tmp_path, games)

    assert app.remote.get('/api/i18n').json()['clock'] is None


def test_a_phone_reads_the_pages_words_too(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)

    assert app.remote.get('/api/i18n').json()['lang'] == app.state.effective_lang()
