"""A game's build in a process of its own, which ends with it and gives its memory back."""

import multiprocessing
import os
from pathlib import Path

import pytest
from fake_games import BrokenGame, DyingGame, FakeBotW, PidGame

from hyrule_progress.core import buildapart
from hyrule_progress.core.game import BuildJob, Built


def request(assets: Path, seen: list) -> BuildJob:
    return BuildJob({'path': '/games/botw', 'game': True}, assets, 'USen', lambda frac, msg: seen.append((frac, msg)))


def test_the_build_runs_in_another_process_and_says_how_far_it_is(tmp_path: Path):
    seen: list = []

    built = buildapart.build_apart(PidGame(), request(tmp_path, seen))

    assert int((tmp_path / 'pid').read_text()) != os.getpid()
    assert (built, seen) == (Built(lang='USen', warnings=['no outfits']), [(0.5, 'drawing')])
    assert (tmp_path / 'map_data.json').is_file()


def test_a_failed_build_fails_here_as_it_did_there_with_where_it_broke(tmp_path: Path):
    with pytest.raises(RuntimeError) as failed:
        buildapart.build_apart(BrokenGame(), request(tmp_path, []))

    assert str(failed.value) == 'no map in these files'
    assert 'in build' in ''.join(failed.value.__notes__)


def test_a_build_whose_process_dies_says_so(tmp_path: Path):
    with pytest.raises(RuntimeError, match='exit code 3'):
        buildapart.build_apart(DyingGame(), request(tmp_path, []))


def test_the_process_starts_with_the_apps_log_and_builds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    logs: list = []
    monkeypatch.setattr(buildapart, 'start_log', lambda frozen, path: logs.append(path))
    here, there = multiprocessing.Pipe(duplex=False)

    buildapart.main(buildapart.GameBuild(FakeBotW(), request(tmp_path, [])), there)

    assert (here.recv(), here.recv()[0], logs) == (('progress', 0.5, 'drawing'), 'built', [buildapart.LOG])


def test_a_build_whose_app_has_gone_stops_at_its_next_word(tmp_path: Path):
    here, there = multiprocessing.Pipe(duplex=False)
    here.close()

    buildapart.build_here(buildapart.GameBuild(FakeBotW(), request(tmp_path, [])), there)

    assert not (tmp_path / 'map_data.json').exists()


def test_the_app_builds_its_games_apart(tmp_path: Path):
    apart = buildapart.Apart(FakeBotW())

    assert (apart.name, apart.data_version) == ('BOTW', FakeBotW.data_version)
    assert apart.build(request(tmp_path, [])) == Built(lang='USen', warnings=['no outfits'])


def test_the_icons_are_drawn_in_another_process_too(tmp_path: Path):
    buildapart.Apart(PidGame()).build_icons({'path': '/games/botw'}, tmp_path)

    assert int((tmp_path / 'icons-pid').read_text()) != os.getpid()


def test_the_icons_work_draws_the_games_icons(tmp_path: Path):
    buildapart.IconsBuild(PidGame(), {'path': '/games/botw'}, tmp_path)(lambda frac, msg: None)

    assert (tmp_path / 'icons-pid').is_file()


def test_icons_that_fail_there_fail_here(tmp_path: Path):
    with pytest.raises(OSError, match='no icons'):
        buildapart.Apart(BrokenGame()).build_icons({'path': '/games/botw'}, tmp_path)


def test_a_failed_build_is_sent_back_whole_and_fails_there_too(tmp_path: Path):
    here, there = multiprocessing.Pipe(duplex=False)

    with pytest.raises(RuntimeError):
        buildapart.build_here(buildapart.GameBuild(BrokenGame(), request(tmp_path, [])), there)

    kind, failure = here.recv()
    assert (kind, type(failure), str(failure)) == ('failed', RuntimeError, 'no map in these files')


def children() -> list[int]:
    """This process's child processes (Linux: /proc), the resource tracker multiprocessing starts among them."""
    found = []
    for stat in Path('/proc').glob('[0-9]*/stat'):
        try:
            fields = stat.read_text().rsplit(')', 1)[1].split()
        except OSError:  # gone while being read
            continue
        if int(fields[1]) == os.getpid():
            found.append(int(stat.parent.name))
    return found


@pytest.mark.skipif(not Path('/proc/self/stat').is_file(), reason='reads the processes from /proc')
def test_once_built_the_app_keeps_no_process_of_it_not_even_multiprocessings_tracker(tmp_path: Path):
    buildapart.build_apart(FakeBotW(), request(tmp_path, []))

    assert children() == []
