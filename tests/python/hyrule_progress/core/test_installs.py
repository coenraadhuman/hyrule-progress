"""Finding PC port installs: the folders searched, and each folder once."""

from pathlib import Path

import pytest

from hyrule_progress.core import installs
from hyrule_progress.games.botw.game import BotW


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
