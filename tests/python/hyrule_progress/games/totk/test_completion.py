"""Which save flag completes which of Tears of the Kingdom's map layers, read from a save's flag table and GUIDs."""

from hyrule_progress.games.totk.completion import STATUS_CLEAR, STATUS_ENTER, STATUS_OPEN, Flags
from hyrule_progress.games.totk.gamehash import mmh3

DONE, FOUND, ENTERED, NEW = 1, 2, 3, 4


def test_each_layer_is_done_by_its_own_rule():
    flags = Flags({DONE: STATUS_CLEAR, FOUND: STATUS_OPEN, 9: 1}, {7})
    data = {
        'shrines': [{'completion_hash': h} for h in (DONE, FOUND, NEW)],
        'lightroots': [{'completion_hash': h} for h in (DONE, FOUND)],
        'caves': [{'completion_hash': 9}, {'completion_hash': NEW}],
        'sages_wills': [{'guid_hash': '7'}, {'guid_hash': '8'}],
        'cooking_pots': [{'position': {}}],
        'dragons': [{'position': {}}],
    }

    done = flags.done(data)

    assert (done['shrine'], done['lightroot'], done['cave']) == ([True, False, False], [False, True], [True, False])
    assert (done['sages_will'], done['cooking_pot'], done['stable']) == ([True, False], [False], [])
    assert done['dragon'] == [False]


def test_an_armor_chest_counts_once_its_armor_was_had():
    flags = Flags({mmh3('IsGet.Armor_1_Head'): 1}, set())
    chests = [
        {'guid_hash': '8', 'drop': 'Armor_1_Head'},
        {'guid_hash': '9', 'drop': 'Armor_2_Head'},
        {'guid_hash': '5'},
    ]

    assert flags.done({'armor_chests': chests, 'treasure_chests': chests})['armor_chest'] == [True, False, False]
    assert flags.done({'treasure_chests': chests})['treasure_chest'] == [False, False, False]


def test_a_shrine_is_found_once_its_door_opened_or_link_went_in():
    flags = Flags({DONE: STATUS_CLEAR, FOUND: STATUS_OPEN, ENTERED: STATUS_ENTER}, set())

    found = flags.found({'shrines': [{'completion_hash': h} for h in (DONE, FOUND, ENTERED, NEW)]})

    assert found == {'shrine': [False, True, True, False]}


def test_the_statuses_are_the_hashes_of_their_names():
    assert (mmh3('Clear'), mmh3('Open'), mmh3('Enter')) == (STATUS_CLEAR, STATUS_OPEN, STATUS_ENTER)
