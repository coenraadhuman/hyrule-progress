"""An armor piece's effect, named in the game's own words: by its own name, or the one the game's text files it
under; a few joined into one; one the game has no words for left out."""

import pytest

from hyrule_progress.core.effects import EffectNames

NAMES = EffectNames({'ResistCold': 'Cold Resistance', 'Fireproof': 'Flame Guard'}, {'ResistBurn': 'Fireproof'})


@pytest.mark.parametrize(
    ('kind', 'label'),
    [
        ('ResistCold', 'Cold Resistance'),
        ('ResistBurn', 'Flame Guard'),
        ('ResistColdAndResistBurn', 'Cold Resistance · Flame Guard'),
        ('ResistColdAndWarmth', 'Cold Resistance'),
        ('Warmth', ''),
        ('None', ''),
        ('', ''),
        (None, ''),
    ],
)
def test_an_effect_is_named_in_the_games_words(kind: str | None, label: str):
    assert NAMES.label(kind) == label
