"""Settings and data kept per game, and moving what a BotW-only version left behind into BotW's place."""

from pathlib import Path

import pytest

from hyrule_progress.core.config import (
    game_dir,
    game_settings,
    load_config,
    migrate,
    move_old_data,
    save_config,
    set_up,
)

OLD = {
    'install_dir': '/games/savagewind',
    'lang': 'EUen',
    'ui': {'tab': 'quests'},
    'game_exe': '/games/savagewind/savagewind',
    'savagewind_control_port': 7778,
    'lan': True,
    'lan_markers': True,
    'update_check': False,
}


def test_a_botw_only_config_becomes_botw_settings():
    assert migrate(OLD) == {
        'game': 'botw',
        'games': {
            'botw': {
                'install_dir': '/games/savagewind',
                'lang': 'EUen',
                'ui': {'tab': 'quests'},
                'game_exe': '/games/savagewind/savagewind',
                'savagewind_control_port': 7778,
            }
        },
        'lan': True,
        'lan_markers': True,
        'update_check': False,
    }


@pytest.mark.parametrize(
    'cfg', [{}, {'lan': True}, {'game': 'totk', 'games': {'totk': {'install_dir': '/games/totk'}}}]
)
def test_leaves_a_config_without_old_settings_alone(cfg: dict):
    assert migrate(cfg) == cfg


def test_game_settings_are_kept_in_the_config():
    cfg: dict = {}

    game_settings(cfg, 'totk')['install_dir'] = '/games/totk'

    assert cfg == {'games': {'totk': {'install_dir': '/games/totk'}}}


def test_each_game_has_its_own_folder(tmp_path: Path):
    assert game_dir(tmp_path, 'totk') == tmp_path / 'games' / 'totk'


def old_data(data: Path) -> None:
    (data / 'assets').mkdir(parents=True)
    (data / 'assets' / 'map_data.json').write_text('{}')
    (data / 'markers.json').write_text('[]')


def test_moves_botw_data_into_its_game_folder(tmp_path: Path):
    old_data(tmp_path)

    note = move_old_data(tmp_path)

    botw = tmp_path / 'games' / 'botw'
    assert (botw / 'assets' / 'map_data.json').read_text() == '{}'
    assert (botw / 'markers.json').read_text() == '[]'
    assert not (tmp_path / 'assets').exists()
    assert not (tmp_path / 'markers.json').exists()
    assert note == f'moved the Breath of the Wild data to {botw}'


def test_moves_nothing_once_botw_has_its_folder(tmp_path: Path):
    old_data(tmp_path)
    (tmp_path / 'games' / 'botw').mkdir(parents=True)

    assert move_old_data(tmp_path) == ''
    assert (tmp_path / 'assets').is_dir()


def test_moves_nothing_without_old_data(tmp_path: Path):
    assert move_old_data(tmp_path) == ''
    assert not (tmp_path / 'games').exists()


def test_keeps_the_old_data_when_it_cannot_be_moved(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    old_data(tmp_path)

    def refuse(self: Path, target: Path) -> Path:
        raise PermissionError('in use')

    monkeypatch.setattr(Path, 'rename', refuse)

    note = move_old_data(tmp_path)

    assert (tmp_path / 'markers.json').is_file()
    assert note == f'could not move the Breath of the Wild data to {tmp_path / "games" / "botw"} (in use)'


def test_tries_again_on_the_next_start_after_a_failed_move(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    old_data(tmp_path)
    real_rename = Path.rename

    def refuse_markers(self: Path, target: Path) -> Path:
        if self.name == 'markers.json':
            raise PermissionError('in use')
        return real_rename(self, target)

    with monkeypatch.context() as m:
        m.setattr(Path, 'rename', refuse_markers)
        move_old_data(tmp_path)

    assert (tmp_path / 'assets' / 'map_data.json').is_file()
    assert move_old_data(tmp_path).startswith('moved')
    assert (tmp_path / 'games' / 'botw' / 'markers.json').is_file()


def test_keeps_the_old_data_when_the_game_folder_cannot_be_made(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    old_data(tmp_path)

    def refuse(self: Path, *args: object, **kwargs: object) -> None:
        raise PermissionError('read-only')

    monkeypatch.setattr(Path, 'mkdir', refuse)

    assert move_old_data(tmp_path).startswith('could not move')
    assert (tmp_path / 'assets').is_dir()


def test_the_config_is_saved_and_read_back(tmp_path: Path):
    path = tmp_path / 'data' / 'config.json'

    save_config(path, {'game': 'totk'})

    assert load_config(path) == {'game': 'totk'}


def test_a_missing_config_reads_as_empty(tmp_path: Path):
    assert load_config(tmp_path / 'config.json') == {}


def test_a_game_is_set_up_once_its_install_folder_is_kept():
    cfg = {'games': {'botw': {'install_dir': '/games/botw'}, 'totk': {'lang': 'EUde'}}}

    assert (set_up(cfg, 'botw'), set_up(cfg, 'totk'), set_up({}, 'botw')) == (True, False, False)
