"""Reading the game files once per build: what a build asks for twice is read the first time only."""

from hyrule_progress.core.reads import Reads


def test_what_is_read_from_the_game_files_is_read_once():
    reads = []
    files = Reads()

    first = files.memo('flags', lambda: reads.append(1) or {'a': 1})
    again = files.memo('flags', lambda: reads.append(2) or {'b': 2})

    assert first is again
    assert reads == [1]
