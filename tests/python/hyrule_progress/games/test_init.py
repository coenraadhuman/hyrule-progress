"""The games as the app starts with them: what serving loads, apart from what only a build needs."""

import subprocess
import sys
from pathlib import Path

# Only a build reads the game files (in a process of its own, core/buildapart.py): the app serving beside the game
# keeps none of these libraries, nor the games' build_* modules, in its memory.
BUILD_ONLY = ('evfl', 'oead', 'zstandard', 'PIL')
# The app started, with each game's checks at start (is the map, are the icons from this version?) run.
LOADED_BY_THE_APP = """
import pathlib, sys, hyrule_progress.app
for game in hyrule_progress.games.all_games().values():
    game.tiles_current(pathlib.Path(sys.argv[1])), game.icons_current(pathlib.Path(sys.argv[1]))
print(*sys.modules)
"""


def build_only(module: str) -> bool:
    return module.split('.')[0] in BUILD_ONLY or '.build_' in module


def test_the_app_and_its_games_load_nothing_only_a_build_needs(tmp_path: Path):
    app = [sys.executable, '-c', LOADED_BY_THE_APP, str(tmp_path)]

    started = subprocess.run(app, capture_output=True, text=True, check=True)

    assert sorted(m for m in started.stdout.split() if build_only(m)) == []
