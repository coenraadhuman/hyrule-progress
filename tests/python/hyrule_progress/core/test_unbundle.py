"""A program the packaged app starts doesn't inherit the app's own unpacked folder in its library search path, nor
the AppImage runtime's variables about this app."""

import os
import sys
from types import SimpleNamespace

import pytest

from hyrule_progress.core import unbundle
from hyrule_progress.core.unbundle import NoBundleDllDirectory, restore_system_libraries, unbundled_env

BUNDLE = '/tmp/_MEI123'


def path(*dirs: str) -> str:
    return os.pathsep.join(dirs)


def test_the_appimage_runtimes_variables_are_left_out():
    env = {'APPIMAGE': '/apps/hp.AppImage', 'APPDIR': '/tmp/.mount', 'ARGV0': 'hp', 'OWD': '/home', 'HOME': '/home'}

    assert unbundled_env(env, None) == {'HOME': '/home'}


def test_the_bundle_leaves_the_path():
    env = {'PATH': path(BUNDLE, '/usr/bin', '', BUNDLE + '/')}

    assert unbundled_env(env, BUNDLE) == {'PATH': '/usr/bin'}


def test_the_library_path_from_before_the_app_started_comes_back():
    env = {'PATH': '/usr/bin', 'LD_LIBRARY_PATH': BUNDLE, 'LD_LIBRARY_PATH_ORIG': '/opt/lib'}

    assert unbundled_env(env, BUNDLE) == {'PATH': '/usr/bin', 'LD_LIBRARY_PATH': '/opt/lib'}


def test_the_bundle_leaves_the_library_path():
    kept = unbundled_env({'LD_LIBRARY_PATH': path(BUNDLE, '/opt/lib')}, BUNDLE)
    only_bundle = unbundled_env({'LD_LIBRARY_PATH': BUNDLE}, BUNDLE)

    assert kept == {'PATH': '', 'LD_LIBRARY_PATH': '/opt/lib'}
    assert only_bundle == {'PATH': ''}


@pytest.mark.parametrize(
    ('env', 'left'),
    [
        ({'LD_LIBRARY_PATH': BUNDLE, 'LD_LIBRARY_PATH_ORIG': '/lib', 'HOME': '/h'}, {'LD_LIBRARY_PATH': '/lib'}),
        ({'LD_LIBRARY_PATH': BUNDLE, 'HOME': '/h'}, {}),
    ],
)
def test_the_app_itself_gets_the_systems_libraries_back(env: dict[str, str], left: dict[str, str]):
    restore_system_libraries(env)

    assert env == {'HOME': '/h', **left}


@pytest.fixture
def kernel32(monkeypatch: pytest.MonkeyPatch) -> list[str | None]:
    """A made-up ctypes.windll.kernel32 (Windows only), noting each DLL directory set."""
    calls: list[str | None] = []
    windll = SimpleNamespace(kernel32=SimpleNamespace(SetDllDirectoryW=calls.append))
    monkeypatch.setitem(sys.modules, 'ctypes', SimpleNamespace(windll=windll))
    return calls


def test_on_windows_the_dll_directory_is_cleared_while_starting(monkeypatch: pytest.MonkeyPatch, kernel32: list):
    monkeypatch.setattr(unbundle, 'WINDOWS', True)

    with NoBundleDllDirectory(BUNDLE):
        during = list(kernel32)

    assert during == [None]
    assert kernel32 == [None, BUNDLE]


@pytest.mark.parametrize(('windows', 'bundle'), [(False, BUNDLE), (True, None)])
def test_nothing_to_clear_elsewhere_or_unpackaged(
    monkeypatch: pytest.MonkeyPatch, kernel32: list, windows: bool, bundle: str | None
):
    monkeypatch.setattr(unbundle, 'WINDOWS', windows)

    with NoBundleDllDirectory(bundle):
        pass

    assert kernel32 == []
