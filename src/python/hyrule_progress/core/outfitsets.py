"""Armor pieces in sets: the pieces of one series (the game's own series id) together, each set named by what its
pieces' names share. The games have no text for set names, and the pieces' names are in the game's language, so
the set names are too: 'Climbing', 'Kletter…', '… of Time'."""

from collections import Counter

NO_SERIES = frozenset({'', 'None'})
MORE = '…'  # where a set's name leaves out the rest of its pieces' names
WORD_GAP = ' '
TRIM = ' -・'  # a word gap or joiner left at the cut
MIN_SHARED = 3  # fewer shared letters than this name nothing: the set takes its first piece's name


def by_series(pieces):
    """[{'name', 'pieces'}]: each set where its first piece is in the game's order (the pieces' 'sort'). Sets whose
    pieces share the same part (German names the Hylian and the Soldier's pieces 'Hylia-…') take their first pieces'
    names, so no two sets have one name."""
    groups = {}
    for p in pieces:
        groups.setdefault(_series(p), []).append(p)
    ordered = sorted(groups.values(), key=lambda group: group[0]['sort'])
    names = [set_name([p['name'] for p in group]) for group in ordered]
    taken = Counter(names)
    return [
        {'name': name if taken[name] == 1 else group[0]['name'], 'pieces': group}
        for name, group in zip(names, ordered, strict=True)
    ]


def set_name(names):
    """What the names share, at their start or their end (whichever is longer); the first name when it's too
    little."""
    distinct = list(dict.fromkeys(names))
    start, start_in_word = _shared_start(distinct)
    end_reversed, end_in_word = _shared_start(_reversed(distinct))
    end = end_reversed[::-1]
    candidates = [
        (start, f'{start}{MORE}' if start_in_word else start),
        (end, f'{MORE}{end}' if end_in_word else f'{MORE}{WORD_GAP}{end}'),
    ]
    shared, label = max(candidates, key=lambda c: len(c[0]))
    return label if len(distinct) > 1 and len(shared) >= MIN_SHARED else distinct[0]


def _series(piece):
    series = piece.get('series') or ''
    return piece['id'] if series in NO_SERIES else series


def _reversed(names):
    return [n[::-1] for n in names]


def _shared_start(names):
    """(the names' shared start, whether it ends inside a word): cut back to the last whole word when the names
    have word gaps; kept whole (marked) when they don't, as in compound words and Japanese."""
    shared = _common_start(names)
    if not _in_word(names, shared):
        return shared.strip(TRIM), False
    if WORD_GAP in shared:
        return shared[: shared.rindex(WORD_GAP)].strip(TRIM), False
    return shared, True


def _common_start(names):
    """The longest start every name has (the first and last in sort order bound it)."""
    first, last = min(names), max(names)
    differ = (i for i, (a, b) in enumerate(zip(first, last, strict=False)) if a != b)
    return first[: next(differ, len(first))]


def _in_word(names, shared):
    return shared[-1:].isalnum() and all(n[len(shared) : len(shared) + 1].isalnum() for n in names)
