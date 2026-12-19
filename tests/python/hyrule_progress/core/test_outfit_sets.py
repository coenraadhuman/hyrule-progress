"""Armor pieces in sets: those of one series together, each set named by what its pieces' names share (the games
have no text for set names), so it reads in the game's language."""

from typing import Any

import pytest

from hyrule_progress.core.outfitsets import by_series, set_name


@pytest.mark.parametrize(
    ('names', 'name'),
    [
        (['Climbing Bandanna', 'Climbing Gear', 'Climbing Boots'], 'Climbing'),
        (['Kletterhelm', 'Klettershirt', 'Kletterhose'], 'Kletter…'),
        (['クライムバンダナ', 'クライムウェア'], 'クライム…'),
        (['Cap of Time', 'Tunic of Time', 'Trousers of Time'], '… of Time'),
        (['Vah Ruta Divine Helm', 'Vah Medoh Divine Helm'], '… Divine Helm'),
        (['Hylian Hood', 'Hylian Hood', 'Hylian Tunic'], 'Hylian'),
        (['Hylian Tunic', 'Hylian Trousers'], 'Hylian'),
        (['Ruby Circlet'], 'Ruby Circlet'),
        (['Hood', 'Robe'], 'Hood'),
        (['神獣兵装・ルタの兜', '神獣兵装・メドーの兜'], '神獣兵装'),
    ],
)
def test_a_set_is_named_by_what_its_pieces_share(names: list[str], name: str):
    assert set_name(names) == name


def piece(pid: str, name: str, series: str, sort: int) -> dict[str, Any]:
    return {'id': pid, 'name': name, 'series': series, 'sort': sort}


def test_pieces_of_a_series_are_one_set_in_the_games_order():
    pieces = [
        piece('a', 'Zora Helm', 'Zora', 2),
        piece('b', 'Tunic', '', 0),
        piece('c', 'Zora Armor', 'Zora', 3),
        piece('d', 'Shirt', 'None', 1),
    ]

    sets = by_series(pieces)

    assert [(s['name'], [p['id'] for p in s['pieces']]) for s in sets] == [
        ('Tunic', ['b']),
        ('Shirt', ['d']),
        ('Zora', ['a', 'c']),
    ]


def test_sets_whose_pieces_share_the_same_part_take_their_first_pieces_names():
    pieces = [
        piece('a', 'Hylia-Kapuze', 'Hylia', 0),
        piece('b', 'Hylia-Hose', 'Hylia', 1),
        piece('c', 'Hylia-Helm', 'HyliaArmor', 2),
        piece('d', 'Hylia-Panzer', 'HyliaArmor', 3),
    ]

    assert [s['name'] for s in by_series(pieces)] == ['Hylia-Kapuze', 'Hylia-Helm']
