import os
import sys
from pathlib import Path

import pytest

from hyrule_progress.core import webbuild
from hyrule_progress.core.webbuild import Bun, PageBuildError, build_if_changed, needs_build

BUILT_AT = 1_000_000.0


class FakeRunner:
    """What bun was asked to do, answering each with `code`."""

    def __init__(self, code: int = 0):
        self.code, self.calls = code, []

    def __call__(self, args: list[str], cwd: Path) -> int:
        self.calls.append((args, cwd))
        return self.code


def repo(tmp_path: Path, *, built: bool = True, installed: bool = True) -> tuple[Path, Path]:
    """A repository with the page's source and, when `built`, a page built after it."""
    (tmp_path / 'src' / 'web' / 'core').mkdir(parents=True)
    for name in ('src/web/core/main.tsx', 'package.json', 'bun.lock', 'tsconfig.json'):
        (tmp_path / name).write_text('x')
        os.utime(tmp_path / name, (BUILT_AT - 10, BUILT_AT - 10))
    if installed:
        (tmp_path / 'node_modules').mkdir()
    marker = tmp_path / 'out' / 'index.html'
    if built:
        marker.parent.mkdir()
        marker.write_text('<!DOCTYPE html>')
        os.utime(marker, (BUILT_AT, BUILT_AT))
    return tmp_path, marker


def touch(path: Path) -> None:
    os.utime(path, (BUILT_AT + 10, BUILT_AT + 10))


def test_a_page_built_after_its_source_needs_no_build(tmp_path):
    root, marker = repo(tmp_path)
    assert not needs_build(root, marker)


@pytest.mark.parametrize('changed', ['src/web/core/main.tsx', 'package.json', 'bun.lock', 'tsconfig.json'])
def test_a_change_to_the_source_the_packages_or_the_compiler_settings_needs_a_build(tmp_path, changed):
    root, marker = repo(tmp_path)
    touch(root / changed)
    assert needs_build(root, marker)


def test_a_page_never_built_needs_a_build(tmp_path):
    root, marker = repo(tmp_path, built=False)
    assert needs_build(root, marker)


def test_a_new_file_in_the_source_needs_a_build(tmp_path):
    root, marker = repo(tmp_path)
    new = root / 'src' / 'web' / 'games' / 'botw' / 'game.ts'
    new.parent.mkdir(parents=True)
    new.write_text('x')
    touch(new)
    assert needs_build(root, marker)


def test_nothing_runs_when_the_page_is_current(tmp_path):
    root, marker = repo(tmp_path)
    run = FakeRunner()
    assert not build_if_changed(root, marker, Bun('bun', run))
    assert run.calls == []


def test_a_changed_page_is_built_with_bun(tmp_path):
    root, marker = repo(tmp_path)
    touch(root / 'src' / 'web' / 'core' / 'main.tsx')
    run = FakeRunner()
    assert build_if_changed(root, marker, Bun('bun', run))
    assert run.calls == [(['bun', 'run', 'build:web'], root)]


def test_the_packages_are_installed_first_when_they_are_not_there(tmp_path):
    root, marker = repo(tmp_path, built=False, installed=False)
    run = FakeRunner()
    build_if_changed(root, marker, Bun('bun', run))
    assert [args for args, _ in run.calls] == [['bun', 'install', '--frozen-lockfile'], ['bun', 'run', 'build:web']]


def test_a_failed_build_says_what_failed(tmp_path):
    root, marker = repo(tmp_path, built=False)
    with pytest.raises(PageBuildError, match='bun run build:web'):
        build_if_changed(root, marker, Bun('bun', FakeRunner(code=1)))


def test_without_bun_an_older_page_is_still_served(tmp_path, caplog):
    root, marker = repo(tmp_path)
    touch(root / 'package.json')
    assert not build_if_changed(root, marker, None)
    assert [(r.levelname, 'bun is not installed' in r.message) for r in caplog.records] == [('WARNING', True)]


def test_without_bun_and_without_a_page_it_says_how_to_get_bun(tmp_path):
    root, marker = repo(tmp_path, built=False)
    with pytest.raises(PageBuildError, match=r'https://bun\.sh'):
        build_if_changed(root, marker, None)


def test_bun_runs_the_program_in_the_repository(tmp_path):
    code = Bun(sys.executable).run([sys.executable, '-c', 'import os, sys; sys.exit(len(os.listdir()))'], tmp_path)
    assert code == 0


def test_bun_s_own_folder_comes_first_on_the_path_of_what_it_runs(tmp_path, monkeypatch):
    # `bun run build:web` starts the script through a shell, which finds bun on the PATH again: bun may be only in
    # ~/.bun/bin, where its installer puts it
    show_path = 'import os, sys; sys.exit(os.environ["PATH"].split(os.pathsep)[0] != os.path.dirname(sys.executable))'
    monkeypatch.setenv('PATH', str(tmp_path))
    assert Bun(sys.executable).run([sys.executable, '-c', show_path], tmp_path) == 0


def test_the_packaged_app_builds_nothing(monkeypatch):
    monkeypatch.setattr(webbuild, 'FROZEN', True)
    monkeypatch.setattr(webbuild, 'build_if_changed', lambda *a: pytest.fail('built in the packaged app'))
    webbuild.from_source()


def test_a_run_from_source_builds_the_page_with_the_bun_it_finds(tmp_path, monkeypatch):
    root, marker = repo(tmp_path)
    seen = []
    monkeypatch.setattr(webbuild, 'FROZEN', False)
    monkeypatch.setattr(webbuild, 'ROOT', root)
    monkeypatch.setattr(webbuild, 'WEB', marker.parent)
    monkeypatch.setattr(webbuild, 'find_bun', lambda: '/opt/bun')
    monkeypatch.setattr(webbuild, 'build_if_changed', lambda *a: seen.append(a) or True)
    webbuild.from_source()
    assert seen == [(root, marker, Bun('/opt/bun'))]


def test_a_run_from_source_stops_with_the_reason_when_the_page_cannot_be_built(tmp_path, monkeypatch):
    root, marker = repo(tmp_path, built=False)
    monkeypatch.setattr(webbuild, 'FROZEN', False)
    monkeypatch.setattr(webbuild, 'ROOT', root)
    monkeypatch.setattr(webbuild, 'WEB', marker.parent)
    monkeypatch.setattr(webbuild, 'find_bun', lambda: None)
    with pytest.raises(SystemExit, match=r'https://bun\.sh'):
        webbuild.from_source()


def test_bun_is_found_on_the_path(monkeypatch):
    monkeypatch.setattr(webbuild.shutil, 'which', lambda name: f'/usr/bin/{name}')
    assert webbuild.find_bun() == '/usr/bin/bun'


def test_bun_is_found_where_its_installer_puts_it(tmp_path, monkeypatch):
    installed = tmp_path / '.bun' / 'bin' / 'bun'
    installed.parent.mkdir(parents=True)
    installed.write_text('')
    monkeypatch.setattr(webbuild.shutil, 'which', lambda name: None)
    monkeypatch.setattr(webbuild.Path, 'home', lambda: tmp_path)
    assert webbuild.find_bun() == str(installed)


def test_no_bun_anywhere(tmp_path, monkeypatch):
    monkeypatch.setattr(webbuild.shutil, 'which', lambda name: None)
    monkeypatch.setattr(webbuild.Path, 'home', lambda: tmp_path)
    assert webbuild.find_bun() is None
