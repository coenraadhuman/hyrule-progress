"""Drawing a game's map tiles: each one not drawn yet, in worker processes when there is more than one, with the
progress bar weighted by the size of each tile, and one by one when worker processes can't be started."""

from concurrent.futures.process import BrokenProcessPool
from pathlib import Path

import pytest
from fake_tiles import paint, refuse

from hyrule_progress.core import tiles
from hyrule_progress.core.tiles import Tile


def level(tmp_path: Path, lod: str, n: int) -> list[Tile]:
    return [Tile(f'tile {lod}/{col}', str(tmp_path / lod), lod, col, 0) for col in range(n)]


def test_a_tile_knows_its_pieces_and_whether_it_is_drawn(tmp_path: Path):
    tile = Tile('big', str(tmp_path / '00'), '00', 1, 2)

    assert [p.name for _, _, p in tile.dests()][:2] == ['4-8.webp', '5-8.webp']
    assert not tile.drawn()
    paint(tile)
    assert tile.drawn()
    assert len(list((tmp_path / '00').iterdir())) == 16


def test_each_tile_is_drawn_with_the_progress_weighted_by_its_size(tmp_path: Path):
    todo = level(tmp_path, '02', 2) + level(tmp_path, '00', 1)
    seen: list[tuple[float, str]] = []

    tiles.draw_all(todo, paint, lambda frac, msg: seen.append((frac, msg)), workers=1)

    assert all(t.drawn() for t in todo)
    assert seen == [
        (pytest.approx(1 / 102), 'Drawing the map… 1/3'),
        (pytest.approx(2 / 102), 'Drawing the map… 2/3'),
        (1, 'Drawing the map… 3/3'),
    ]


def test_tiles_already_drawn_are_kept(tmp_path: Path):
    todo = level(tmp_path, '01', 2)
    tiles.draw_all(todo, paint, lambda frac, msg: None, workers=1)

    tiles.draw_all(todo, refuse, lambda frac, msg: None, workers=1)


def test_tiles_are_drawn_in_worker_processes(tmp_path: Path):
    todo = level(tmp_path, '02', 3)

    tiles.draw_all(todo, paint, lambda frac, msg: None, workers=2)

    assert all(t.drawn() for t in todo)


def test_without_worker_processes_the_rest_is_drawn_here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    class NoPool:
        def __init__(self, *args: object, **kwargs: object):
            raise BrokenProcessPool('no worker processes here')

    monkeypatch.setattr(tiles.cf, 'ProcessPoolExecutor', NoPool)
    todo = level(tmp_path, '02', 2)

    tiles.draw_all(todo, paint, lambda frac, msg: None, workers=2)

    assert all(t.drawn() for t in todo)
