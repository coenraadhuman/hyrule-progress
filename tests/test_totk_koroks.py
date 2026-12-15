"""Tears of the Kingdom's Korok puzzles: a route only when the puzzle's pieces are found nearby."""

from hyrule_progress.games.totk.koroks import Puzzles, koroks

TRAIL, RACE, GLIDE = 3, 4, 11


def test_a_puzzle_without_its_pieces_has_no_route():
    puzzles = Puzzles()
    puzzles.korok_kind = {1: ('Npc_HiddenKorokGround', TRAIL), 2: ('Npc_HiddenKorokGround', RACE),
                          3: ('Npc_HiddenKorokGround', GLIDE)}  # fmt: skip
    puzzles.start_blocks = [[0, 0, 0]]  # a start block, but nothing to land on

    seeds, friends = koroks({'HiddenKorok': {'1': [0, 0, 0], '2': [9, 0, 0], '3': [5, 0, 0]}}, puzzles)

    assert [s['type'] for s in seeds] == ['Flower trail', 'Race to the goal', 'Land on the target']
    race = {'start': {'x': 0, 'y': 0, 'z': 0}, 'end': {'x': 9, 'y': 0, 'z': 0}}
    assert [s.get('path') for s in seeds] == [None, race, None]
    assert friends == []
