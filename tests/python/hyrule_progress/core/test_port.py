"""What both PC ports share of being a Game: reaching their own install, save and language code, the build's
progress in parts, the build's meta.json files, and the parts the map works without."""

import logging
import struct
from dataclasses import replace
from pathlib import Path

import pytest
from fake_port import CODE, OneSave, Port, SaveError

from hyrule_progress.core import port as ported
from hyrule_progress.core.game import Assets, BuildJob, Built
from hyrule_progress.core.livereply import Dialect


def test_a_ported_game_takes_its_binary_saves_and_languages_from_its_code():
    assert Port.exe_names == ('port.exe', 'port')
    assert Port.save_errors == (SaveError, struct.error)
    assert (Port.languages, Port.default_lang, Port.locales) == ({'USen': 'English (US)'}, 'USen', {'USen': 'en-US'})


def test_a_ported_game_asks_its_code(tmp_path: Path):
    port = Port()

    assert port.inspect(tmp_path)['path'] == str(tmp_path)
    assert port.detect_installs() == [{'path': 'found'}]
    assert port.saves(tmp_path) == [(0, tmp_path / 'slot0')]
    assert port.save_info(tmp_path / 'slot0') == {'play_time': 60, 'opened': 'slot0'}
    assert port.game_language('C:/Games') == 'lang of C:/Games'


def test_a_ported_game_reads_progress_from_the_save_its_code_opens(tmp_path: Path):
    result = Port().read_progress(tmp_path / 'slot0', Assets(map_data={}))

    assert result == {'play_time': 60, 'opened': 'slot0', 'player': None, 'done': {}, 'found': {}}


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


def job(tmp_path: Path, keep_tiles: bool = False, lang: str = 'EUde') -> tuple[BuildJob, list[tuple[float, str]]]:
    seen: list[tuple[float, str]] = []
    return BuildJob({'path': 'x'}, tmp_path, lang, lambda f, m: seen.append((f, m)), keep_tiles=keep_tiles), seen


def test_the_map_is_drawn_first_then_its_icons(tmp_path: Path):
    build, seen = job(tmp_path)
    drawn: list[str] = []

    ported.draw_base(
        build, lambda progress: (drawn.append('tiles'), progress(0.5, 'Tiles 1/2')), lambda: drawn.append('icons')
    )

    assert drawn == ['tiles', 'icons']
    assert seen == [(0, 'Drawing the map from your game files…'), (pytest.approx(0.3), 'Tiles 1/2')]


def test_kept_tiles_are_not_drawn_again_and_failed_icons_stop_nothing(tmp_path: Path):
    build, seen = job(tmp_path, keep_tiles=True)

    def icons() -> None:
        raise KeyError('timg/__Combined.bntx')

    ported.draw_base(build, lambda progress: pytest.fail('tiles drawn'), icons)

    assert seen == []


@pytest.mark.parametrize(('asked', 'built'), [('EUde', 'EUde'), ('JPja', 'USen')])
def test_the_build_is_in_the_language_asked_for_if_the_game_files_have_it(tmp_path: Path, asked: str, built: str):
    build, _ = job(tmp_path, lang=asked)

    assert Port().build_language(build, ['EUde', 'USen']) == built


def test_a_build_draws_the_map_then_reads_the_data_in_the_language_the_files_have(tmp_path: Path):
    port = Port()
    build, _ = job(tmp_path, lang='JPja')

    assert port.build(build) == Built('USen', ['Outfit list not built: cut short'])
    assert port.done[:3] == ['tiles from romfs of x to tiles', 'icons from romfs of x to gameicons', 'map in USen']


def test_icons_alone_are_drawn_from_the_install(tmp_path: Path):
    port = Port()

    port.build_icons({'path': 'x'}, tmp_path)

    assert port.done == ['icons from romfs of x to gameicons']


def test_a_ported_game_follows_link_only_when_its_port_speaks_the_control_protocol():
    class TalkingSave(OneSave):
        speaks = Dialect('port:', 'Not yet', 'port_number', teleports=False)

    class Talking(Port):
        code = replace(CODE, install=TalkingSave())

    assert Port().live_position({}) is None
    live = Talking().live_position({'port_number': 7001})
    assert live is not None
    assert live.port == 7001
