"""What a PC port's build is made of: the progress of each part as a share of the whole, the build's meta.json files,
and the parts the map works without."""

import logging
from pathlib import Path

import pytest

from hyrule_progress.core import port as ported


def test_a_part_of_the_build_reports_its_share_of_the_whole():
    seen: list[tuple[float, str]] = []

    ported.stage(lambda frac, msg: seen.append((frac, msg)), 0.6, 0.8)(0.5, 'Finding shrines')

    assert seen == [(pytest.approx(0.7), 'Finding shrines')]


def test_a_meta_file_is_read(tmp_path: Path):
    (tmp_path / 'meta.json').write_text('{"version": 3}')

    assert ported.read_meta(tmp_path / 'meta.json') == {'version': 3}


@pytest.mark.parametrize('text', [None, 'not json'])
def test_a_missing_or_broken_meta_file_is_empty(tmp_path: Path, text: str | None):
    if text is not None:
        (tmp_path / 'meta.json').write_text(text)

    assert ported.read_meta(tmp_path / 'meta.json') == {}


def test_an_optional_part_that_builds_gives_no_warning():
    built: list[str] = []

    assert ported.optional('Quest list', lambda: built.append('quests')) == ''
    assert built == ['quests']


def test_an_optional_part_that_fails_is_logged_and_becomes_a_warning(caplog: pytest.LogCaptureFixture):
    def build() -> None:
        raise KeyError('Quest/Main.byml')

    with caplog.at_level(logging.ERROR):
        warning = ported.optional('Quest list', build)

    assert warning == "Quest list not built: 'Quest/Main.byml'"
    assert caplog.records[0].message == 'Quest list not built'
    assert caplog.records[0].exc_info
