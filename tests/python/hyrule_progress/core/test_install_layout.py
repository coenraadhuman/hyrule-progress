"""What every PC port's install check shares: the game binary on either system, the notes on what a folder lacks,
the most recently used save folder, and the search for installs. A made-up port: port.exe, files/ and
saves/<user>/N.sav."""

import os
from pathlib import Path

import pytest

from hyrule_progress.core import installs
from hyrule_progress.core.installs import InstallLayout


class Port(InstallLayout):
    name = 'Made-up Port'
    exes = ('port.exe', 'port')
    inside = 'files or saves'
    files = 'files'
    where = 'the one with {exe}'

    def __init__(self, known: list[Path] | None = None):
        self.known = known or []

    def has_game_files(self, root: Path) -> bool:
        return (root / 'files').is_dir()

    def is_install(self, folder: Path) -> bool:
        return self.has_game_files(folder) or self.has_game_exe(folder)

    def save_root(self, root: Path) -> Path:
        return root / 'saves'

    def saves(self, save_dir: Path) -> list[tuple[int, Path]]:
        return sorted((int(f.stem), f) for f in Path(save_dir).glob('*.sav'))

    def user_folders(self, folder: Path) -> list[Path]:
        return [d for d in folder.glob('*') if d.is_dir()]

    def known_roots(self) -> list[Path]:
        return self.known


def port(folder: Path, users: tuple[str, ...] = (), game: bool = True) -> Path:
    folder.mkdir(parents=True)
    (folder / 'port').write_bytes(b'')
    if game:
        (folder / 'files').mkdir()
    for user in users:
        (folder / 'saves' / user).mkdir(parents=True)
        (folder / 'saves' / user / '0.sav').write_bytes(b'')
    return folder


@pytest.mark.parametrize(('windows', 'exe'), [(True, 'port.exe'), (False, 'port')])
def test_the_game_binary_is_named_as_on_this_system(monkeypatch: pytest.MonkeyPatch, windows: bool, exe: str):
    monkeypatch.setattr(installs, 'WINDOWS', windows)

    assert Port().game_exe == exe


def test_an_install_with_saves_has_nothing_to_say(tmp_path: Path):
    folder = port(tmp_path / 'p', users=('me',))

    info = Port().inspect(folder / 'files')

    assert (info['ok'], info['exe'], info['path'], info['slots'], info['notes']) == (True, True, str(folder), 1, [])


def test_says_what_a_folder_lacks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(installs, 'WINDOWS', False)
    (tmp_path / 'empty').mkdir()

    assert Port().inspect(tmp_path / 'empty')['notes'] == [
        "This doesn't look like a Made-up Port folder: no port, files or saves inside."
    ]
    assert Port().inspect(port(tmp_path / 'nofiles', game=False))['notes'] == [
        'No game files (files) here. The map, the collectibles and the quests are built from '
        "Made-up Port's game files, so pick the Made-up Port folder (the one with port)."
    ]
    assert Port().inspect(port(tmp_path / 'nosaves'))['notes'] == [
        'No saves yet. Play until the game saves once, and the map will pick it up.'
    ]


def test_the_most_recently_used_user_folder_holds_the_saves(tmp_path: Path):
    saves = port(tmp_path / 'p', users=('old', 'new')) / 'saves'
    old_time = (saves / 'new').stat().st_mtime - 100
    os.utime(saves / 'old', (old_time, old_time))

    assert Port().saves_under(saves) == saves / 'new'
    assert Port().saves_under(saves / 'old') == saves / 'old'
    assert Port().saves_under(tmp_path / 'nope') is None


def test_an_unreadable_save_folder_has_no_saves(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    calls = []

    def refuse(self: Path, pattern: str):
        calls.append(pattern)
        if len(calls) > 1:
            raise PermissionError('no access')
        return iter(())

    monkeypatch.setattr(Path, 'glob', refuse)

    assert Port().saves_under(tmp_path) is None


def test_the_ports_own_folders_are_looked_at_first(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    port(tmp_path / 'games' / 'found')
    mine = port(tmp_path / 'mine', users=('me',))
    (tmp_path / 'games' / 'other').mkdir()
    monkeypatch.setattr(installs, 'search_bases', lambda: [tmp_path / 'games'])

    found = Port(known=[mine]).detect_installs()

    assert [Path(i['path']).name for i in found] == ['mine', 'found']
