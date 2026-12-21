"""Work in the background, on real threads."""

import threading

from hyrule_progress.core.threads import Threads


def test_threads_run_work_now_and_later():
    done = threading.Event(), threading.Event()

    Threads().now(done[0].set)
    Threads().after(0.0, done[1].set)
    Threads().after(60.0, done[1].clear).cancel()

    assert done[0].wait(5) and done[1].wait(5)
