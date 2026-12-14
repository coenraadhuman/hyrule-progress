"""Shared pytest fixtures.

Tests never use the game's files or anyone's saves, and never write game data into the repository: build what a
test needs (a small save, a few placed actors) in `tmp_path` from made-up values.
"""

import pytest
from fake_games import FakeBotW, FakeTotK

from hyrule_progress.core.game import Game


@pytest.fixture
def games() -> dict[str, Game]:
    """A BotW and a TotK, made up."""
    return {'botw': FakeBotW(), 'totk': FakeTotK()}
