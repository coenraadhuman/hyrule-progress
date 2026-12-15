"""Where Tears of the Kingdom's built data goes when a build_*.py is run on its own (the app passes its own folder)."""

from ...core.config import game_dir
from ...core.paths import DATA

ASSETS = game_dir(DATA, 'totk') / 'assets'
