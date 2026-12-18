"""Tears of the Kingdom's (TotK Recomp's) install folders and saves."""

import json
import os
from pathlib import Path

import pytest

from hyrule_progress.core import installs
from hyrule_progress.games.totk import install


def totk_recomp(folder: Path, slots: tuple[int, ...] = (), game: bool = True, user: str = 'user_0') -> Path:
    """A made-up TotK Recomp folder: the game binary, romfs/index.json and
    profile/save/<user>/slot_0X/progress.sav."""
    (folder / 'romfs').mkdir(parents=True)
    if game:
        (folder / 'romfs' / 'index.json').write_text('{"files": []}')
    (folder / install.LAYOUT.game_exe).write_bytes(b'')
    for slot in slots:
        slot_dir = folder / 'profile' / 'save' / user / f'slot_{slot:02d}'
        slot_dir.mkdir(parents=True)
        (slot_dir / 'progress.sav').write_bytes(b'')
    return folder


def test_a_totk_recomp_folder_with_saves_is_ready(tmp_path: Path):
    folder = totk_recomp(tmp_path / 'totk', slots=(0, 1))

    info = install.LAYOUT.inspect(folder / 'romfs')  # anything inside it will do

    assert info['ok'] and info['exe']
    assert info['path'] == str(folder)
    assert info['save_dir'] == str(folder / 'profile' / 'save' / 'user_0')
    assert info['slots'] == 2
    assert info['notes'] == []


@pytest.mark.parametrize(
    ('make', 'note'),
    [
        (lambda p: p, "doesn't look like a TotK Recomp folder"),
        (lambda p: totk_recomp(p, game=False), 'No game files'),
        (lambda p: totk_recomp(p), 'No saves yet'),
    ],
)
def test_says_what_is_missing(tmp_path: Path, make, note: str):
    folder = tmp_path / 'totk'
    folder.mkdir()
    make(folder)

    assert note in install.LAYOUT.inspect(folder)['notes'][0]


def test_a_missing_folder_is_not_one(tmp_path: Path):
    info = install.LAYOUT.inspect(tmp_path / 'nope')

    assert not info['ok']
    assert info['notes'] == ['This folder does not exist.']


def test_a_plain_save_folder_is_found(tmp_path: Path):
    (tmp_path / 'saves' / 'slot_03').mkdir(parents=True)
    (tmp_path / 'saves' / 'slot_03' / 'progress.sav').write_bytes(b'')

    info = install.LAYOUT.inspect(tmp_path / 'saves')

    assert info['save_dir'] == str(tmp_path / 'saves')
    assert not info['ok']


def test_the_latest_user_folder_is_the_save_folder(tmp_path: Path):
    folder = totk_recomp(tmp_path / 'totk', slots=(0,), user='old')
    totk_recomp(tmp_path / 'other', slots=(0,), user='new')
    newer = folder / 'profile' / 'save' / 'new'
    (tmp_path / 'other' / 'profile' / 'save' / 'new').rename(newer)
    old = folder / 'profile' / 'save' / 'old'
    old_time = old.stat().st_mtime - 100
    os.utime(old, (old_time, old_time))

    assert install.LAYOUT.saves_under(folder / 'profile' / 'save') == newer


def test_saves_are_listed_by_slot(tmp_path: Path):
    folder = totk_recomp(tmp_path / 'totk', slots=(2, 0))
    save_dir = folder / 'profile' / 'save' / 'user_0'

    assert install.LAYOUT.saves(save_dir) == [
        (0, save_dir / 'slot_00' / 'progress.sav'),
        (2, save_dir / 'slot_02' / 'progress.sav'),
    ]
    assert install.LAYOUT.saves(tmp_path / 'nope') == []
    assert install.LAYOUT.saves_under(tmp_path / 'nope') is None


def test_an_unreadable_save_folder_has_no_saves(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def refuse(self: Path, pattern: str):
        raise PermissionError('no access')

    monkeypatch.setattr(Path, 'glob', refuse)

    assert install.LAYOUT.saves_under(tmp_path) is None
    assert install.LAYOUT.saves(tmp_path) == []


def test_finds_installs_in_the_search_folders(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    totk_recomp(tmp_path / 'games' / 'totk', slots=(0,))
    totk_recomp(tmp_path / 'games' / 'totk-nosaves')
    (tmp_path / 'games' / 'other').mkdir()
    monkeypatch.setattr(installs, 'search_bases', lambda: [tmp_path / 'games', tmp_path / 'nope'])
    monkeypatch.setattr(install, 'recomp_last_install', lambda: tmp_path / 'games' / 'totk')
    monkeypatch.delenv('TOTK_DIR', raising=False)

    found = install.LAYOUT.detect_installs()

    assert [Path(i['path']).name for i in found] == ['totk', 'totk-nosaves']


def test_the_env_folder_is_looked_at_first(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    totk_recomp(tmp_path / 'mine', slots=(0,))
    monkeypatch.setattr(installs, 'search_bases', list)
    monkeypatch.setattr(install, 'recomp_last_install', lambda: None)
    monkeypatch.setenv('TOTK_DIR', str(tmp_path / 'mine'))

    assert [i['path'] for i in install.LAYOUT.detect_installs()] == [str(tmp_path / 'mine')]


def test_totk_recomps_setup_says_where_it_installed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    state = tmp_path / 'state' / 'totk-recomp'
    state.mkdir(parents=True)
    (state / 'setup.json').write_text(json.dumps({'dest': str(tmp_path / 'games' / 'totk')}))
    monkeypatch.setattr(install, 'WINDOWS', False)
    monkeypatch.setenv('XDG_STATE_HOME', str(tmp_path / 'state'))

    assert install.recomp_last_install() == tmp_path / 'games' / 'totk'


def test_totk_recomps_setup_file_on_windows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    state = tmp_path / 'TotK Recomp'
    state.mkdir()
    (state / 'setup.json').write_text(json.dumps({'dest': str(tmp_path / 'totk')}))
    monkeypatch.setattr(install, 'WINDOWS', True)
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path))

    assert install.recomp_last_install() == tmp_path / 'totk'


@pytest.mark.parametrize('content', ['', '{"dest": "relative/folder"}', '{"dest": 3}', '[]'])
def test_no_install_without_a_usable_setup_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str):
    (tmp_path / 'totk-recomp').mkdir()
    if content:
        (tmp_path / 'totk-recomp' / 'setup.json').write_text(content)
    monkeypatch.setattr(install, 'WINDOWS', False)
    monkeypatch.setenv('XDG_STATE_HOME', str(tmp_path))

    assert install.recomp_last_install() is None
