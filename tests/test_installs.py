"""Finding PC port installs, and Breath of the Wild's (Savage Wind's) folders and saves."""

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
    (folder / install.GAME_EXE).write_bytes(b'')
    for slot in slots:
        (folder / 'save' / 'save_0' / str(slot)).mkdir(parents=True)
        (folder / 'save' / 'save_0' / str(slot) / 'game_data.sav').write_bytes(b'')
    return folder


def test_a_savage_wind_folder_with_saves_is_ready(tmp_path: Path):
    folder = savage_wind(tmp_path / 'sw', slots=(0, 1))

    info = install.inspect(folder / 'save')  # anything inside it will do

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

    assert note in install.inspect(folder)['notes'][0]


def test_a_missing_folder_is_not_one(tmp_path: Path):
    assert install.inspect(tmp_path / 'nope') == {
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

    info = install.inspect(tmp_path / 'saves')

    assert info['save_dir'] == str(tmp_path / 'saves')
    assert not info['ok']


def test_saves_are_listed_by_slot(tmp_path: Path):
    folder = savage_wind(tmp_path / 'sw', slots=(2, 0))
    save_dir = folder / 'save' / 'save_0'

    assert BotW().saves(save_dir) == [(0, save_dir / '0' / 'game_data.sav'), (2, save_dir / '2' / 'game_data.sav')]
    assert install.saves(tmp_path / 'nope') == []
    assert install.saves_under(tmp_path / 'nope') is None


def test_finds_installs_in_the_search_folders(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    savage_wind(tmp_path / 'games' / 'sw', slots=(0,))
    savage_wind(tmp_path / 'games' / 'sw-nosaves')
    (tmp_path / 'games' / 'other').mkdir()
    monkeypatch.setattr(installs, 'search_bases', lambda: [tmp_path / 'games', tmp_path / 'nope'])
    monkeypatch.setattr(install, 'recomp_last_install', lambda: tmp_path / 'games' / 'sw')
    monkeypatch.delenv('BOTW_DIR', raising=False)

    found = install.detect_installs()

    assert [Path(i['path']).name for i in found] == ['sw', 'sw-nosaves']


def test_the_env_folder_is_looked_at_first(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    savage_wind(tmp_path / 'mine', slots=(0,))
    monkeypatch.setattr(installs, 'search_bases', list)
    monkeypatch.setattr(install, 'recomp_last_install', lambda: None)
    monkeypatch.setenv('BOTW_DIR', str(tmp_path / 'mine'))

    assert [i['path'] for i in install.detect_installs()] == [str(tmp_path / 'mine')]


def test_savage_winds_own_data_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv('SAVAGEWIND_DATA_ROOT', str(tmp_path))
    assert install.recomp_last_install() == tmp_path
    monkeypatch.delenv('SAVAGEWIND_DATA_ROOT')
    monkeypatch.setenv('XDG_DATA_HOME', str(tmp_path))
    monkeypatch.setattr(install, 'WINDOWS', False)
    monkeypatch.setattr(install, 'MACOS', False)
    assert install.recomp_last_install() == tmp_path / 'savagewind'


def test_the_same_folder_counts_once(tmp_path: Path):
    (tmp_path / 'a').mkdir()

    assert installs.unique([tmp_path / 'a', tmp_path / 'a' / '..' / 'a', tmp_path]) == [tmp_path / 'a', tmp_path]


def test_search_folders_include_home_games_and_drives(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setattr(installs, 'drives', lambda: [tmp_path])
    monkeypatch.setattr(Path, 'home', lambda: tmp_path / 'home')

    bases = installs.search_bases()

    assert tmp_path / 'Games' in bases
    assert tmp_path / 'home' / 'Games' in bases


def test_drives_on_linux_are_opt_and_the_mounts(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(installs, 'WINDOWS', False)
    monkeypatch.setattr(installs, 'subfolders', lambda p: [p / 'sd'] if p.name in ('mnt', 'media') else [])

    assert installs.drives() == [Path('/opt'), Path('/mnt/sd'), Path('/media/sd'), Path('/run/media/sd')]


def test_drives_on_windows_are_the_drive_letters(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(installs, 'WINDOWS', True)
    monkeypatch.setattr(installs.os.path, 'exists', lambda p: p in ('C:/', 'D:/'))

    assert installs.drives() == [Path('C:/'), Path('D:/')]
    monkeypatch.setattr(installs, 'drives', list)
    assert all('share' not in str(b) for b in installs.search_bases())  # no XDG data folder on Windows


def test_savage_winds_default_folder_on_macos_and_windows(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv('SAVAGEWIND_DATA_ROOT', raising=False)
    monkeypatch.setattr(install, 'MACOS', True)
    assert install.recomp_last_install() == Path.home() / 'Library' / 'Application Support' / 'local.savagewind'
    monkeypatch.setattr(install, 'MACOS', False)
    monkeypatch.setattr(install, 'WINDOWS', True)
    assert install.recomp_last_install() is None  # next to savagewind.exe: found by the search


def test_an_unreadable_save_folder_has_no_saves(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def refuse(self: Path, pattern: str):
        raise PermissionError('no access')

    monkeypatch.setattr(Path, 'glob', refuse)

    assert install.saves_under(tmp_path) is None


def test_subfolders_of_a_missing_folder_are_none(tmp_path: Path):
    assert installs.subfolders(tmp_path / 'nope') == []


def test_page_words_name_this_systems_binary(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr('hyrule_progress.core.game.WINDOWS', False)

    assert BotW().platform_text('Start savagewind.exe') == 'Start savagewind'


def test_botw_map_and_icons_are_current_when_built_by_this_version(tmp_path: Path):
    from hyrule_progress.games.botw import build_icons, maptiles

    botw = BotW()
    (tmp_path / 'tiles').mkdir()
    (tmp_path / 'gameicons').mkdir()
    assert not botw.tiles_current(tmp_path)

    (tmp_path / 'tiles' / 'meta.json').write_text(f'{{"version": {maptiles.TILES_VERSION}}}')
    (tmp_path / 'gameicons' / 'meta.json').write_text(f'{{"version": {build_icons.VERSION - 1}}}')

    assert botw.tiles_current(tmp_path)
    assert not botw.icons_current(tmp_path)
