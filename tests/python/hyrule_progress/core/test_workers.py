"""Running slow Python over many files in worker processes, or in this one when those can't be started."""

import concurrent.futures as cf
import logging

import pytest

from hyrule_progress.core import workers


def test_one_worker_runs_each_item_here():
    assert workers.each(abs, [-1, 2, -3], workers=1) == [1, 2, 3]


def test_several_workers_give_the_results_in_order():
    assert workers.each(abs, [-1, 2, -3, 4, -5], workers=2) == [1, 2, 3, 4, 5]


def test_runs_here_when_workers_cannot_start(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture):
    def no_processes(*args, **kwargs):
        raise OSError('no processes')

    monkeypatch.setattr(cf, 'ProcessPoolExecutor', no_processes)

    with caplog.at_level(logging.WARNING):
        assert workers.each(abs, [-1, -2], workers=2) == [1, 2]
    assert 'no processes' in caplog.text


def test_one_item_needs_no_workers(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(cf, 'ProcessPoolExecutor', None)

    assert workers.each(abs, [-7]) == [7]
