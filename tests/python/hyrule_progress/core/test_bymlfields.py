"""A quick look into a big BYML document: one field of each entry of a list, the rest left unread. Made-up documents."""

from game_files import Typed, byml

from hyrule_progress.core.bymlfields import field_of_each


def test_one_field_of_each_entry():
    doc = byml({'Objs': [{'HashId': 7, 'Name': 'A'}, {'Name': 'B'}, {'HashId': Typed(0xD3, 4000000000)}], 'Rails': []})

    assert field_of_each(doc, 'Objs', 'HashId') == [7, None, 4000000000]


def test_nothing_without_the_list_or_its_entries():
    assert field_of_each(byml({'Rails': []}), 'Objs', 'HashId') == []
    assert field_of_each(byml({'Objs': [1, 'two']}), 'Objs', 'HashId') == [None, None]
