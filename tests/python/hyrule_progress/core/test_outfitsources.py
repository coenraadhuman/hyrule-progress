"""Where to get each outfit piece, as both games collect it: one source per kind, seller and spot, the first-time
ones first, and each spot named after the town it is in or the place nearest to it."""

from typing import Any

from hyrule_progress.core.outfitsources import Places, Sources


def pieces() -> list[dict[str, Any]]:
    hood = {'id': 'Hood', 'levels': [{'actor': 'Hood'}, {'actor': 'Hood_1'}], 'sources': []}
    return [hood, {'id': 'Boots', 'levels': [{'actor': 'Boots'}], 'sources': []}]


def shop(who: str, place: str = 'Kakariko', point: list[float] | None = None, rebuy: bool = False) -> dict:
    return {'type': 'shop', 'who': who, 'place': place, 'points': [point or [0, 0, 0]], 'rebuy': rebuy}


def test_a_piece_has_each_source_once_whichever_level_it_names():
    hood, boots = pieces()
    sources = Sources([hood, boots])

    sources.add('Hood', shop('Pikango'))
    sources.add('Hood_1', shop('Pikango'))  # the same shop, for the upgraded hood
    sources.add('Hood', shop('Pikango', point=[5, 0, 5]))  # the same shopkeeper elsewhere
    sources.add('Hood', {'type': 'quest', 'quest': 'Find the hood', 'text': 'Find it'})
    sources.add('Hood', {'type': 'quest', 'quest': 'Find the hood', 'text': 'Find it'})
    sources.add('Gloves', shop('Pikango'))  # not a piece of the list

    assert [(s['type'], s.get('who'), s['points'][0] if s.get('points') else None) for s in hood['sources']] == [
        ('shop', 'Pikango', [0, 0, 0]),
        ('shop', 'Pikango', [5, 0, 5]),
        ('quest', None, None),
    ]
    assert boots['sources'] == []


def test_first_time_sources_come_first_and_shops_that_only_restock_last():
    hood, _ = pieces()
    sources = Sources([hood])
    for source in (
        shop('Restock', rebuy=True),
        shop('Pikango'),
        {'type': 'chest', 'place': 'Hyrule Field', 'points': [[1, 0, 1]]},
        {'type': 'amiibo'},
        {'type': 'shrine', 'place': 'Ja Baij', 'points': []},
        {'type': 'gift', 'who': 'Impa', 'place': 'Kakariko', 'points': []},
    ):
        sources.add('Hood', source)

    sources.sort()

    assert [s['type'] for s in hood['sources']] == ['amiibo', 'gift', 'chest', 'shrine', 'shop', 'shop']
    assert hood['sources'][-1]['rebuy'] is True


TOWNS = [('Kakariko Village', [100.0, 0.0, 100.0])]
MARKERS = [
    ('Kakariko Village', [100.0, 0.0, 100.0]),
    ('Lantern Lake', [160.0, 0.0, 100.0]),
    ('Sky Tower', [130.0, 300.0, 100.0]),  # high above the village
]


def test_a_shop_is_named_after_the_town_it_is_in():
    places = Places(TOWNS, MARKERS, near_town=100)

    assert places.shop([150.0, 0.0, 100.0]) == 'Kakariko Village'  # nearer Lantern Lake, but in town
    assert places.shop([300.0, 0.0, 100.0]) == 'Lantern Lake'  # out of town: the nearest place


def test_a_spot_is_named_after_the_nearest_place_counting_height():
    places = Places(TOWNS, MARKERS, near_town=100)

    assert places.near([150.0, 0.0, 100.0]) == 'Lantern Lake'
    assert places.near([128.0, 0.0, 100.0]) == 'Kakariko Village'  # right below Sky Tower
    assert places.near([128.0, 290.0, 100.0]) == 'Sky Tower'
    assert Places([], [], near_town=100).near([0.0, 0.0, 0.0]) == ''
