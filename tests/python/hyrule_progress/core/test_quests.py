"""What both games build alike for the quest list: where a quest starts, and how many starts were found."""

from hyrule_progress.core import quests

STEPS = [
    {'name': 'Ready', 'points': []},
    {'name': 'Step1', 'points': [[10, 0, 10], [20, 0, 20]]},
    {'name': 'Step2', 'points': [[30, 0, 30]]},
]


def test_a_quest_starts_where_its_giver_is():
    givers = [[1, 0, 1], [2, 0, 2], [3, 0, 3], [4, 0, 4], [5, 0, 5]]

    assert quests.start(givers, STEPS) == {'points': givers[:4], 'exact': True}


def test_without_its_giver_a_quest_starts_near_its_first_step_on_the_map():
    assert quests.start([], STEPS) == {'points': [[10, 0, 10], [20, 0, 20]], 'exact': False}


def test_a_quest_with_nothing_on_the_map_has_no_start():
    assert quests.start([], [{'name': 'Ready', 'points': []}]) == {'points': [], 'exact': False}


def test_how_many_starts_were_found():
    found = [
        {'start': {'points': [[1, 0, 1]], 'exact': True}},
        {'start': {'points': [[1, 0, 1]], 'exact': False}},
        {'start': {'points': [[2, 0, 2]], 'exact': False}},
        {'start': {'points': [], 'exact': False}},
    ]

    assert quests.start_counts(found) == 'starts: 1 exact, 2 approximate, 1 none'
