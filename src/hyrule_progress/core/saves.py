"""The saves of the game shown: the slot list, and each slot's progress, read again when the game was writing the
file at the time."""

import threading
import time
from pathlib import Path
from typing import Any

from .filecache import FileCache
from .game import Assets, Game

RETRIES = 5  # the game may be writing the save: read it again this many times
RETRY_WAIT_S = 0.3


class Saves:
    def __init__(self, game: Game, folder: Path | None, built: Assets):
        self.game, self.folder, self.built = game, folder, built
        self.lock = threading.Lock()
        self.cache: dict[int, tuple[tuple[int, int], dict]] = {}
        self.infos = FileCache(game.save_info)  # slot list: polled every few seconds

    def slots(self) -> list[dict[str, Any]]:
        if not self.folder:
            return []
        return [self._slot(slot, f) for slot, f in self.game.saves(self.folder)]

    def _slot(self, slot: int, f: Path) -> dict[str, Any]:
        entry: dict[str, Any] = {'slot': slot, 'mtime': f.stat().st_mtime}
        try:
            entry.update(self.infos.get(f))
        except (*self.game.save_errors, OSError) as e:
            entry['error'] = str(e)
        return entry

    def latest_slot(self) -> int | None:
        ok = [s for s in self.slots() if 'error' not in s]
        return max(ok, key=lambda s: (s['mtime'], s.get('playtime', 0)))['slot'] if ok else None

    def progress(self, slot: int) -> dict[str, Any]:
        f = self._file(slot)
        st = f.stat()
        key = (st.st_mtime_ns, st.st_size)
        with self.lock:
            hit = self.cache.get(slot)
            if hit and hit[0] == key:
                return hit[1]
        result = {**self._read(slot, f), 'slot': slot, 'mtime': st.st_mtime}
        with self.lock:
            self.cache[slot] = (key, result)
        return result

    def _file(self, slot: int) -> Path:
        if not self.folder:
            raise ValueError('No save folder set yet.')
        for n, f in self.game.saves(self.folder):
            if n == slot:
                return f
        raise ValueError(f'No save in slot {slot}.')

    def _read(self, slot: int, f: Path) -> dict[str, Any]:
        last: Exception | None = None
        for _ in range(RETRIES):  # the game may be writing the file: retry on a torn read
            try:
                return self.game.read_progress(f, self.built)
            except (*self.game.save_errors, OSError) as e:
                last = e
                time.sleep(RETRY_WAIT_S)
        raise self.game.save_errors[0](f'could not read slot {slot}: {last}')
