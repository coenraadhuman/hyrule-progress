"""The player's own map markers (#11): what the page sends is checked before it is kept in markers.json."""

import json

import pytest

from hyrule_progress.core import usermarkers


def marker(**changes):
    """A valid marker as the page sends it, with made-up values."""
    m = {
        'id': 'm1',
        'x': 100.5,
        'y': None,
        'z': -250.0,
        'color': 'red',
        'icon': 'mushroom',
        'title': 'Mushroom spot',
        'note': 'Farm here',
    }
    m.update(changes)
    return m


def test_a_valid_marker_is_kept_as_sent():
    assert usermarkers.clean([marker()]) == [marker()]


def test_fields_the_page_doesnt_send_are_dropped():
    assert usermarkers.clean([marker(extra='x')]) == [marker()]


def test_a_height_is_kept_when_there_is_one():
    assert usermarkers.clean([marker(y=12.0)])[0]['y'] == 12.0


def test_title_and_note_are_trimmed_and_cut_to_their_length():
    long = 'a' * (usermarkers.NOTE_MAX + 50)
    [m] = usermarkers.clean([marker(title=f'  {long}  ', note=long)])
    assert m['title'] == 'a' * usermarkers.TITLE_MAX
    assert m['note'] == 'a' * usermarkers.NOTE_MAX


def test_missing_title_and_note_are_empty():
    m = marker()
    del m['title'], m['note']
    [kept] = usermarkers.clean([m])
    assert (kept['title'], kept['note']) == ('', '')


def test_an_unknown_colour_or_icon_falls_back_to_the_default():
    [m] = usermarkers.clean([marker(color='plaid', icon='spaceship')])
    assert (m['color'], m['icon']) == (usermarkers.COLORS[0], usermarkers.ICONS[0])


@pytest.mark.parametrize(
    'bad',
    [
        marker(x='100'),
        marker(z=None),
        marker(x=float('nan')),
        marker(z=float('inf')),
        marker(x=True),
        marker(y='high'),
        marker(id=''),
        marker(id=7),
        marker(id='x' * 100),
        marker(title=3),
        'not a marker',
    ],
)
def test_a_broken_marker_is_refused(bad):
    with pytest.raises(ValueError):
        usermarkers.clean([bad])


def test_the_list_must_be_a_list():
    with pytest.raises(ValueError):
        usermarkers.clean({'id': 'm1'})


def test_two_markers_with_one_id_are_refused():
    with pytest.raises(ValueError):
        usermarkers.clean([marker(), marker(x=1.0)])


def test_too_many_markers_are_refused():
    many = [marker(id=f'm{i}') for i in range(usermarkers.MAX_MARKERS + 1)]
    with pytest.raises(ValueError):
        usermarkers.clean(many)


def test_saved_markers_load_back(tmp_path):
    path = tmp_path / 'markers.json'
    saved = usermarkers.save(path, [marker(extra='dropped')])
    assert saved == [marker()]
    assert usermarkers.load(path) == [marker()]


def test_saving_creates_the_folder(tmp_path):
    path = tmp_path / 'new' / 'markers.json'
    usermarkers.save(path, [])
    assert usermarkers.load(path) == []


def test_saving_a_broken_list_keeps_the_old_file(tmp_path):
    path = tmp_path / 'markers.json'
    usermarkers.save(path, [marker()])
    with pytest.raises(ValueError):
        usermarkers.save(path, [marker(x='nowhere')])
    assert usermarkers.load(path) == [marker()]


def test_no_file_yet_means_no_markers(tmp_path):
    assert usermarkers.load(tmp_path / 'markers.json') == []


@pytest.mark.parametrize('content', ['{not json', json.dumps({'markers': 'nope'}), json.dumps([{'id': 'm1'}])])
def test_an_unreadable_file_means_no_markers(tmp_path, content):
    path = tmp_path / 'markers.json'
    path.write_text(content, encoding='utf-8')
    assert usermarkers.load(path) == []


def test_merging_adds_the_markers_the_file_does_not_have(tmp_path):
    path = tmp_path / 'markers.json'
    usermarkers.save(path, [marker(), marker(id='m2', title='Mine')])

    added = usermarkers.merge(path, [marker(id='m2', title='Theirs'), marker(id='m3')])

    assert added == 1
    assert [(m['id'], m['title']) for m in usermarkers.load(path)] == [
        ('m1', 'Mushroom spot'),
        ('m2', 'Mine'),  # (the same marker: the one kept here stays)
        ('m3', 'Mushroom spot'),
    ]


def test_merging_into_no_file_writes_one(tmp_path):
    path = tmp_path / 'new' / 'markers.json'

    assert usermarkers.merge(path, [marker()]) == 1
    assert usermarkers.load(path) == [marker()]


def test_merging_past_the_limit_is_refused_and_keeps_the_file(tmp_path):
    path = tmp_path / 'markers.json'
    usermarkers.save(path, [marker(id=f'm{i}') for i in range(usermarkers.MAX_MARKERS)])

    with pytest.raises(ValueError):
        usermarkers.merge(path, [marker(id='one-more')])
    assert len(usermarkers.load(path)) == usermarkers.MAX_MARKERS
