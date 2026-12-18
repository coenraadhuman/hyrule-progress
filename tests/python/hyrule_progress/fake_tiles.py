"""Made-up tile drawing for tests of the shared tile loop: functions a worker process can import."""

from PIL import Image

from hyrule_progress.core.tiles import Tile

GREY = (90, 90, 90)
PX = 8  # the made-up tiles' size


def paint(tile: Tile) -> None:
    """Draw a tile as a small grey picture."""
    tile.save(Image.new('RGB', (PX, PX), GREY))


def refuse(tile: Tile) -> None:
    raise AssertionError(f'{tile.source} drawn again')
