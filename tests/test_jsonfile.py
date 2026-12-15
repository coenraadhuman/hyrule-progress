"""Writing the app's JSON files: whole or not at all."""

import json
from pathlib import Path

from hyrule_progress.core import jsonfile


def test_json_is_written_compact_into_a_new_folder(tmp_path: Path):
    path = tmp_path / 'assets' / 'quests.json'

    jsonfile.write(path, {'name': 'Ganondorf', 'ä': [1, 2]})

    assert path.read_text(encoding='utf-8') == '{"name":"Ganondorf","ä":[1,2]}'
    assert json.loads(path.read_text(encoding='utf-8'))['ä'] == [1, 2]
    assert list(path.parent.iterdir()) == [path]  # nothing left beside it


def test_a_file_already_there_is_replaced(tmp_path: Path):
    path = tmp_path / 'quests.json'
    path.write_text('old', encoding='utf-8')

    jsonfile.write(path, [])

    assert path.read_text(encoding='utf-8') == '[]'


def test_a_file_is_read_back(tmp_path: Path):
    path = tmp_path / 'quests.json'
    jsonfile.write(path, {'quests': []})

    assert jsonfile.read(path) == {'quests': []}


def test_a_missing_or_broken_file_reads_as_none(tmp_path: Path):
    (tmp_path / 'broken.json').write_text('{"half', encoding='utf-8')

    assert jsonfile.read(tmp_path / 'missing.json') is None
    assert jsonfile.read(tmp_path / 'broken.json') is None
