"""The setup job: building a game's data from its game files, and telling when that build is out of date."""

import json
from pathlib import Path

import pytest
from fake_games import BrokenGame, FakeBotW

from hyrule_progress.core import setupjob
from hyrule_progress.core.game import BuildJob

INSTALL = {'path': '/games/botw', 'game': True}


def request(assets: Path, install: dict = INSTALL, keep_tiles: bool = False) -> BuildJob:
    return BuildJob(install, assets, 'USen', lambda frac, msg: None, keep_tiles)


def built(assets: Path, **source) -> Path:
    """Assets as a finished build of FakeBotW leaves them."""
    (assets / 'tiles').mkdir(parents=True)
    (assets / 'tiles' / 'meta.json').write_text('{}')
    (assets / 'map_data.json').write_text('{}')
    (assets / 'source.json').write_text(json.dumps({'data_version': FakeBotW.data_version, 'lang': 'USen', **source}))
    return assets


def test_a_new_job_is_running_with_its_message():
    job = setupjob.started('Starting…', upgrade=True)

    assert job == {**setupjob.IDLE_JOB, 'running': True, 'message': 'Starting…', 'upgrade': True}


def test_the_job_reports_progress_rounded():
    job = setupjob.started('Starting…')

    setupjob.reporter(job)(0.12345, 'Drawing')

    assert (job['progress'], job['message']) == (0.123, 'Drawing')


def test_the_map_needs_tiles_and_map_data(tmp_path: Path):
    assert not setupjob.have_assets(tmp_path)
    assert setupjob.have_assets(built(tmp_path))


def test_a_run_builds_and_records_what_it_built(tmp_path: Path):
    job, done = setupjob.started('Starting…'), []

    setupjob.run(FakeBotW(), request(tmp_path), job, lambda: done.append(True))

    source = json.loads((tmp_path / 'source.json').read_text())
    assert (source['data_version'], source['lang'], source['map']) == (FakeBotW.data_version, 'USen', 'game')
    assert job == {**job, 'progress': 1.0, 'message': 'Done', 'done': True, 'running': False, 'warning': 'no outfits'}
    assert done == [True]


def test_a_run_without_game_files_fails(tmp_path: Path):
    job = setupjob.started('Starting…')

    setupjob.run(FakeBotW(), request(tmp_path, {'path': '/games/botw', 'game': False}), job, lambda: None)

    assert job['error'] == 'RuntimeError: No BOTW game files in this folder.'
    assert (job['running'], job['done']) == (False, False)


def test_a_failed_run_is_logged_and_reported(tmp_path: Path, caplog: pytest.LogCaptureFixture):
    job = setupjob.started('Starting…')

    setupjob.run(BrokenGame(), request(tmp_path), job, lambda: None)

    assert job['error'] == 'RuntimeError: no map in these files'
    assert 'Setting up BOTW failed' in caplog.text
    assert not (tmp_path / 'source.json').exists()


def test_an_upgrade_keeps_tiles_that_are_current(tmp_path: Path):
    game = FakeBotW()

    assert not setupjob.keeps_tiles(setupjob.started('Updating'), game, built(tmp_path))
    assert setupjob.keeps_tiles(setupjob.started('Updating', upgrade=True), game, tmp_path)
    assert not setupjob.keeps_tiles(setupjob.started('Updating', upgrade=True), game, tmp_path / 'none')


def test_a_finished_build_in_the_language_asked_for_is_current(tmp_path: Path):
    assert setupjob.is_current(FakeBotW(), built(tmp_path), 'USen')


@pytest.mark.parametrize('source', [{'data_version': 2}, {'lang': 'EUde'}])
def test_an_older_build_or_another_language_is_not_current(tmp_path: Path, source: dict):
    assert not setupjob.is_current(FakeBotW(), built(tmp_path, **source), 'USen')


def test_nothing_built_is_not_current(tmp_path: Path):
    assert not setupjob.is_current(FakeBotW(), tmp_path, 'USen')


def test_the_built_language_is_read_from_the_build(tmp_path: Path):
    assert setupjob.built_lang(tmp_path) is None
    assert setupjob.built_lang(built(tmp_path, lang='EUde')) == 'EUde'


def test_what_setup_built_is_read_back(tmp_path: Path):
    (tmp_path / 'quests.json').write_text('{"q": 1}')

    found = setupjob.read_built(tmp_path)

    assert (found.map_data, found.quests, found.outfits) == (None, {'q': 1}, None)
