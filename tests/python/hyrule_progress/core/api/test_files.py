"""The page's own files and the built lists: stamped, so the browser keeps them, and gzipped."""

from pathlib import Path

from api_client import make

from hyrule_progress.core.game import Game


def test_the_pages_script_is_not_sent_again_while_unchanged(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    first = app.local.get('/app.js')

    again = app.local.get('/app.js', headers={'If-None-Match': first.headers['etag']})

    assert (first.status_code, again.status_code, again.content) == (200, 304, b'')


def test_the_map_data_goes_out_gzipped(tmp_path: Path, games: dict[str, Game]):
    app = make(tmp_path, games)
    app.set_up()

    r = app.local.get('/data/map_data.json', headers={'Accept-Encoding': 'gzip'})

    assert (r.headers['content-encoding'], r.json()) == ('gzip', {'things': [1, 2, 3]})
    assert r.headers['cache-control'] == 'no-cache'
