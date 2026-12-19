"""Slow Python over many game files (decompressing Yaz0, say) in worker processes, one per core, or in this process
when they can't be started."""

import concurrent.futures as cf
import logging
import multiprocessing
import os
from concurrent.futures.process import BrokenProcessPool

MAX_WORKERS = 8
BATCHES_PER_WORKER = 4  # items go to the workers in batches: fewer round trips, still evenly spread

log = logging.getLogger(__name__)


def each(fn, items, workers=None):
    """[fn(item) for item in items], in worker processes when there is more than one item and core. `fn` must be
    importable by a worker."""
    items = list(items)
    workers = workers or max(1, min(os.cpu_count() or 1, MAX_WORKERS))
    if len(items) > 1 and workers > 1:
        try:
            return _in_workers(fn, items, workers)
        except (OSError, BrokenProcessPool) as e:
            log.warning('Worker processes failed (%s): working one by one', e)
    return [fn(item) for item in items]


def _in_workers(fn, items, workers):
    batch = max(1, len(items) // (workers * BATCHES_PER_WORKER))
    # spawn on every system: the app runs other threads, which fork doesn't go well with
    with cf.ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context('spawn')) as pool:
        return list(pool.map(fn, items, chunksize=batch))
