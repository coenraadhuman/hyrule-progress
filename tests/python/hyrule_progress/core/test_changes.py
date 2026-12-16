"""Telling the open pages that something they show may have changed: a save file was written, the setup job moved."""

import asyncio
import threading
from collections.abc import Iterator
from pathlib import Path

from hyrule_progress.core.changes import Changes, FolderWatch

WAIT_S = 5  # (only ever waited out when the test fails)
WRITES, WRITE_WAIT_S = 50, 0.1


def test_a_change_wakes_every_page_waiting_even_from_another_thread():
    changes = Changes()

    async def two_pages() -> list[bool]:
        with changes.subscribe() as one, changes.subscribe() as two:
            threading.Thread(target=changes.notify).start()
            await asyncio.wait_for(asyncio.gather(one.wait(), two.wait()), WAIT_S)
            return [one.is_set(), two.is_set()]

    assert asyncio.run(two_pages()) == [True, True]


def test_a_page_that_has_gone_is_not_told():
    changes = Changes()

    async def gone() -> asyncio.Event:
        with changes.subscribe() as event:
            pass
        changes.notify()
        await asyncio.sleep(0)
        return event

    assert not asyncio.run(gone()).is_set()


class FakeWatch:
    """watchfiles.watch: a batch of changes for each write it is given, until stopped."""

    def __init__(self, writes: int = 0):
        self.writes = writes
        self.folders: list[Path] = []
        self.stopped = threading.Event()

    def __call__(self, folder: Path, stop_event: threading.Event) -> Iterator[set]:
        self.folders.append(folder)
        for _ in range(self.writes):
            yield {('modified', str(folder / '0.sav'))}
        stop_event.wait(WAIT_S)
        self.stopped.set()


class Counted(Changes):
    def __init__(self):
        super().__init__()
        self.count = 0
        self.told = threading.Event()

    def notify(self) -> None:
        self.count += 1
        self.told.set()


def test_each_write_in_the_save_folder_is_a_change(tmp_path: Path):
    changes, fake = Counted(), FakeWatch(writes=2)
    watch = FolderWatch(changes, fake)

    watch.follow(tmp_path)
    changes.told.wait(WAIT_S)
    watch.stop()

    assert (fake.folders, changes.count, fake.stopped.is_set()) == ([tmp_path], 2, True)


def test_another_folder_stops_watching_the_last_one(tmp_path: Path):
    other = tmp_path / 'other'
    other.mkdir()
    fake = FakeWatch()
    watch = FolderWatch(Changes(), fake)

    watch.follow(tmp_path)
    watch.follow(tmp_path)  # (the same folder again: still the one watch)
    watch.follow(other)
    first_stopped = fake.stopped.is_set()
    watch.stop()

    assert (fake.folders, first_stopped) == ([tmp_path, other], True)


def test_no_folder_or_a_missing_one_is_not_watched(tmp_path: Path):
    fake = FakeWatch()
    watch = FolderWatch(Changes(), fake)

    watch.follow(None)
    watch.follow(tmp_path / 'missing')
    watch.stop()

    assert fake.folders == []


def test_a_folder_that_goes_away_ends_its_watch(tmp_path: Path):
    def gone(folder: Path, stop_event: threading.Event) -> Iterator[set]:
        raise FileNotFoundError(folder)
        yield set()

    watch = FolderWatch(Changes(), gone)

    watch.follow(tmp_path)
    watch.stop()

    assert watch.folder == tmp_path


def test_watchfiles_sees_a_save_written(tmp_path: Path):
    changes = Counted()
    watch = FolderWatch(changes)

    watch.follow(tmp_path)
    for playtime in range(WRITES):  # (its thread may not be listening yet at the first)
        (tmp_path / '0.sav').write_text(f'{{"playtime": {playtime}}}')
        if changes.told.wait(WRITE_WAIT_S):
            break
    watch.stop()

    assert changes.told.is_set()
