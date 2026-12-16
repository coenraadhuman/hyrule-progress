"""The data folder moving from the old app name (BotWProgressMap) to the new one (HyruleProgress)."""

from pathlib import Path

import pytest

from hyrule_progress.core.paths import adopt_old_folder


def test_moves_the_old_folder_to_the_new_name(tmp_path: Path):
    old, new = tmp_path / 'BotWProgressMap', tmp_path / 'HyruleProgress'
    old.mkdir()
    (old / 'markers.json').write_text('[]')

    assert adopt_old_folder(new, old) == (new, f'moved the data from {old} to {new}')
    assert (new / 'markers.json').read_text() == '[]'
    assert not old.exists()


def test_keeps_the_new_folder_when_both_exist(tmp_path: Path):
    old, new = tmp_path / 'BotWProgressMap', tmp_path / 'HyruleProgress'
    old.mkdir()
    new.mkdir()

    assert adopt_old_folder(new, old) == (new, '')
    assert old.exists()


def test_uses_the_new_folder_when_there_is_no_old_one(tmp_path: Path):
    new = tmp_path / 'HyruleProgress'

    assert adopt_old_folder(new, tmp_path / 'BotWProgressMap') == (new, '')


def test_keeps_using_the_old_folder_when_it_cannot_be_moved(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    old, new = tmp_path / 'BotWProgressMap', tmp_path / 'HyruleProgress'
    old.mkdir()

    def refuse(self: Path, target: Path) -> Path:
        raise PermissionError('in use')

    monkeypatch.setattr(Path, 'rename', refuse)

    folder, note = adopt_old_folder(new, old)

    assert folder == old
    assert note == f'could not move {old} to {new} (in use): using {old}'
