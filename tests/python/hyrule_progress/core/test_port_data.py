"""What both PC ports share of building their data from the game files: the map data first, then the quests and the
outfits, which the map works without, each with its share of the progress bar."""

from pathlib import Path

import pytest
from fake_port import Port

from hyrule_progress.core.game import BuildJob

LONG_MESSAGE = 80  # what the setup page has room for


def data_build(tmp_path: Path, port: Port) -> tuple[list[str], list[tuple[float, str]]]:
    seen: list[tuple[float, str]] = []
    job = BuildJob({'path': 'x'}, tmp_path / 'assets', 'EUde', lambda frac, msg: seen.append((frac, msg)))
    return port.build_data(job, 'the game files', 'EUde'), seen


def test_the_map_data_then_the_quests_then_the_outfits_with_what_the_map_found(tmp_path: Path):
    port = Port()

    warnings, seen = data_build(tmp_path, port)

    assert port.done == ['map in EUde', 'quests to assets', 'outfits with what the map found']
    assert warnings == ['Outfit list not built: cut short']
    assert [msg for _, msg in seen] == [
        'Finding shrines, Koroks and everything else in your game files…',
        'Reading every section of the map from the game files, which takes a while, and saying so at length'[
            :LONG_MESSAGE
        ],
        'Reading the quest list from your game files…',
        'Finding every outfit and where to get it…',
    ]
    assert [frac for frac, _ in seen] == [pytest.approx(f) for f in (0.6, 0.7, 0.8, 0.9)]


def test_quests_that_fail_leave_the_outfits_to_build(tmp_path: Path):
    port = Port(fail_quests=True)

    warnings, _ = data_build(tmp_path, port)

    assert warnings == ["Quest list not built: 'Quest/Main.byml'", 'Outfit list not built: cut short']
    assert port.done[-1] == 'outfits with what the map found'
