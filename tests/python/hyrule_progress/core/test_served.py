import gzip
import os

from hyrule_progress.core.served import Served

GZIP = {'accept-encoding': 'gzip, deflate, br'}


def page_file(tmp_path, name='app.js', body=b'console.log(1);' * 100):
    path = tmp_path / name
    path.write_bytes(body)
    return path


def test_a_file_goes_out_whole_with_a_stamp_to_ask_again_with(tmp_path):
    path = page_file(tmp_path)

    answer = Served('1.0').answer(path, {}, 'no-cache')

    assert (answer.status, answer.body) == (200, path.read_bytes())
    assert answer.headers['Cache-Control'] == 'no-cache'
    assert answer.headers['ETag'].startswith('W/"1.0-')


def test_an_unchanged_file_is_not_sent_again(tmp_path):
    path = page_file(tmp_path)
    served = Served('1.0')
    tag = served.answer(path, {}, 'no-cache').headers['ETag']

    answer = served.answer(path, {'if-none-match': f'"other", {tag}'}, 'no-cache')

    assert (answer.status, answer.body, answer.headers['ETag']) == (304, b'', tag)


def test_a_changed_file_or_a_new_version_has_a_new_stamp(tmp_path):
    path = page_file(tmp_path)
    tag = Served('1.0').answer(path, {}, 'no-cache').headers['ETag']
    os.utime(path, ns=(1, 1))

    assert Served('1.0').answer(path, {'if-none-match': tag}, 'no-cache').status == 200
    assert Served('1.1').answer(path, {}, 'no-cache').headers['ETag'] != tag


def test_text_goes_out_gzipped_to_a_browser_that_takes_it(tmp_path):
    path = page_file(tmp_path)

    answer = Served('1.0').answer(path, GZIP, 'no-cache')

    assert answer.headers['Content-Encoding'] == 'gzip'
    assert answer.headers['Vary'] == 'Accept-Encoding'
    assert gzip.decompress(answer.body) == path.read_bytes()
    assert len(answer.body) < len(path.read_bytes()) / 10


def test_the_gzipped_copy_has_its_own_stamp(tmp_path):
    path = page_file(tmp_path)
    served = Served('1.0')
    whole, packed = (served.answer(path, asked, 'no-cache').headers['ETag'] for asked in ({}, GZIP))

    assert whole != packed
    assert served.answer(path, GZIP | {'if-none-match': packed}, 'no-cache').status == 304
    assert served.answer(path, {'if-none-match': packed}, 'no-cache').status == 200


def test_pictures_and_browsers_refusing_gzip_get_the_file_as_it_is(tmp_path):
    picture = page_file(tmp_path, 'tile.webp')
    text = page_file(tmp_path)

    assert 'Content-Encoding' not in Served('1.0').answer(picture, GZIP, 'max-age=1').headers
    assert 'Content-Encoding' not in Served('1.0').answer(text, {'accept-encoding': 'gzip;q=0, br'}, 'x').headers


def test_a_file_is_gzipped_once_until_it_changes(tmp_path, monkeypatch):
    path = page_file(tmp_path)
    served = Served('1.0')
    packed = []
    monkeypatch.setattr('hyrule_progress.core.served.gzip.compress', lambda data, _level: packed.append(1) or data)

    for _ in range(3):
        served.answer(path, GZIP, 'no-cache')
    path.write_bytes(b'changed')
    served.answer(path, GZIP, 'no-cache')

    assert len(packed) == 2
