from types import SimpleNamespace

import pytest

from hyrule_progress.core import server
from hyrule_progress.core.api.guard import markers_editable, post_allowed
from hyrule_progress.core.server import State


class RecordingState(State):
    """A State without its constructor (which reads the config and the built data) that records setup, not runs it."""

    def __init__(self, install, ready):
        self.view = SimpleNamespace(install=install)  # the game shown, as far as rebuilding needs it
        self.is_ready = ready
        self.started = []

    def ready(self):
        return self.is_ready

    def start_setup(self, folder):
        self.started.append(folder)
        return {'path': folder}


def test_rebuild_runs_setup_again_with_the_folder_already_set_up():
    state = RecordingState({'path': '/games/savagewind', 'game': True}, ready=True)

    state.rebuild()

    assert state.started == ['/games/savagewind']


@pytest.mark.parametrize(('install', 'ready'), [(None, False), ({'path': '/games/savagewind'}, False)])
def test_rebuild_before_setup_is_refused(install, ready):
    state = RecordingState(install, ready)

    with pytest.raises(ValueError, match='Set up the app first'):
        state.rebuild()
    assert state.started == []


ON = {'lan_markers': True}


def test_this_device_may_change_anything():
    assert post_allowed('/api/setup/rebuild', remote=False, cfg={})
    assert post_allowed('/api/markers', remote=False, cfg={})


def test_other_devices_change_nothing_by_default():
    assert not post_allowed('/api/markers', remote=True, cfg={})
    assert not markers_editable(remote=True, cfg={})


def test_the_switch_lets_other_devices_save_markers():
    assert post_allowed('/api/markers', remote=True, cfg=ON)
    assert markers_editable(remote=True, cfg=ON)


@pytest.mark.parametrize(
    'path', ['/api/setup/rebuild', '/api/setup/apply', '/api/game/start', '/api/teleport', '/api/lan', '/api/quit']
)
def test_the_switch_opens_nothing_but_markers(path):
    assert not post_allowed(path, remote=True, cfg=ON)


def test_only_a_real_true_turns_it_on():
    assert not post_allowed('/api/markers', remote=True, cfg={'lan_markers': 'yes'})
    assert not markers_editable(remote=True, cfg={'lan_markers': 1})


def window(native: object) -> SimpleNamespace:
    return SimpleNamespace(native=native)


def test_a_windows_app_window_says_when_it_is_maximized(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(server.Ui, 'window', window(SimpleNamespace(WindowState='Maximized')))

    assert server.Ui._maximized() is True


def test_an_app_window_without_a_window_state_is_not_maximized(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(server.Ui, 'window', window(SimpleNamespace()))  # (GTK or Qt, from source)

    assert server.Ui._maximized() is False


def test_a_bug_in_asking_the_window_is_not_hidden(monkeypatch: pytest.MonkeyPatch):
    class Broken:
        @property
        def WindowState(self) -> str:
            raise RuntimeError('window gone')

    monkeypatch.setattr(server.Ui, 'window', window(Broken()))

    with pytest.raises(RuntimeError):
        server.Ui._maximized()
