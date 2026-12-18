"""Breath of the Wild's (Savage Wind's) install folders and saves."""

from pathlib import Path

import pytest

from hyrule_progress.core import installs
from hyrule_progress.games.botw import install
from hyrule_progress.games.botw.game import BotW


def savage_wind(folder: Path, slots: tuple[int, ...] = (), game: bool = True) -> Path:
    """A made-up Savage Wind data folder: the game binary, extracted/romfs and save/save_0/<slot>/game_data.sav."""
    (folder / 'extracted' / 'romfs' / 'Pack').mkdir(parents=True)
    if game:
        (folder / 'extracted' / 'romfs' / 'Pack' / 'Bootup.pack').write_bytes(b'')
    (folder / install.LAYOUT.game_exe).write_bytes(b'')
    for slot in slots:
        (folder / 'save' / 'save_0' / str(slot)).mkdir(parents=True)
        (folder / 'save' / 'save_0' / str(slot) / 'game_data.sav').write_bytes(b'')
    return folder


def test_a_savage_wind_folder_with_saves_is_ready(tmp_path: Path):
    folder = savage_wind(tmp_path / 'sw', slots=(0, 1))

    info = install.LAYOUT.inspect(folder / 'save')  # anything inside it will do

    assert info['ok'] and info['exe']
    assert info['path'] == str(folder)
    assert info['save_dir'] == str(folder / 'save' / 'save_0')
    assert info['slots'] == 2
    assert info['notes'] == []


@pytest.mark.parametrize(
    ('make', 'note'),
    [
        (lambda p: p, "doesn't look like a Savage Wind folder"),
        (lambda p: savage_wind(p, game=False), 'No game files'),
        (lambda p: savage_wind(p), 'No saves yet'),
    ],
)
def test_says_what_is_missing(tmp_path: Path, make, note: str):
    folder = tmp_path / 'sw'
    folder.mkdir()
    make(folder)

    assert note in install.LAYOUT.inspect(folder)['notes'][0]


def test_a_missing_folder_is_not_one(tmp_path: Path):
    assert install.LAYOUT.inspect(tmp_path / 'nope') == {
        'input': str(tmp_path / 'nope'),
        'path': str(tmp_path / 'nope'),
        'game': False,
        'save_dir': None,
        'slots': 0,
        'notes': ['This folder does not exist.'],
        'ok': False,
    }


def test_a_plain_save_folder_is_found(tmp_path: Path):
    (tmp_path / 'saves' / '3').mkdir(parents=True)
    (tmp_path / 'saves' / '3' / 'game_data.sav').write_bytes(b'')

    info = install.LAYOUT.inspect(tmp_path / 'saves')

    assert info['save_dir'] == str(tmp_path / 'saves')
    assert not info['ok']


def test_saves_are_listed_by_slot(tmp_path: Path):
    folder = savage_wind(tmp_path / 'sw', slots=(2, 0))
    save_dir = folder / 'save' / 'save_0'

    assert BotW().saves(save_dir) == [(0, save_dir / '0' / 'game_data.sav'), (2, save_dir / '2' / 'game_data.sav')]
    assert install.LAYOUT.saves(tmp_path / 'nope') == []
    assert install.LAYOUT.saves_under(tmp_path / 'nope') is None


def test_finds_installs_in_the_search_folders(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    savage_wind(tmp_path / 'games' / 'sw', slots=(0,))
    savage_wind(tmp_path / 'games' / 'sw-nosaves')
    (tmp_path / 'games' / 'other').mkdir()
    monkeypatch.setattr(installs, 'search_bases', lambda: [tmp_path / 'games', tmp_path / 'nope'])
    monkeypatch.setattr(install, 'savagewind_data_folder', lambda: tmp_path / 'games' / 'sw')
    monkeypatch.delenv('BOTW_DIR', raising=False)

    found = install.LAYOUT.detect_installs()

    assert [Path(i['path']).name for i in found] == ['sw', 'sw-nosaves']


def test_the_env_folder_is_looked_at_first(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    savage_wind(tmp_path / 'mine', slots=(0,))
    monkeypatch.setattr(installs, 'search_bases', list)
    monkeypatch.setattr(install, 'savagewind_data_folder', lambda: None)
    monkeypatch.setenv('BOTW_DIR', str(tmp_path / 'mine'))

    assert [i['path'] for i in install.LAYOUT.detect_installs()] == [str(tmp_path / 'mine')]


def test_savage_winds_own_data_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv('SAVAGEWIND_DATA_ROOT', str(tmp_path))
    assert install.savagewind_data_folder() == tmp_path
    monkeypatch.delenv('SAVAGEWIND_DATA_ROOT')
    monkeypatch.setenv('XDG_DATA_HOME', str(tmp_path))
    monkeypatch.setattr(install, 'WINDOWS', False)
    monkeypatch.setattr(install, 'MACOS', False)
    assert install.savagewind_data_folder() == tmp_path / 'savagewind'


def test_savage_winds_default_folder_on_macos_and_windows(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv('SAVAGEWIND_DATA_ROOT', raising=False)
    monkeypatch.setattr(install, 'MACOS', True)
    assert install.savagewind_data_folder() == Path.home() / 'Library' / 'Application Support' / 'local.savagewind'
    monkeypatch.setattr(install, 'MACOS', False)
    monkeypatch.setattr(install, 'WINDOWS', True)
    assert install.savagewind_data_folder() is None  # next to savagewind.exe: found by the search


def test_an_unreadable_save_folder_has_no_saves(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def refuse(self: Path, pattern: str):
        raise PermissionError('no access')

    monkeypatch.setattr(Path, 'glob', refuse)

    assert install.LAYOUT.saves_under(tmp_path) is None
