"""What both games share of working out what each tower uncovers from the game's own versions of a map tile: the
uncovered tile, the blueprint, and versions uncovered by only some of the towers."""

from PIL import Image, ImageChops

ON = 255  # a mask's pixel a tower uncovers
SHOWN = 8  # how much closer to the uncovered tile than to the blueprint a pixel looks, to be the tower's


def shown(own: Image.Image, blueprint: Image.Image, uncovered: Image.Image) -> Image.Image:
    """ON where a tower's own version of a tile looks like the uncovered tile rather than the blueprint."""
    from_blueprint = ImageChops.difference(own, blueprint).convert('L')
    from_uncovered = ImageChops.difference(own, uncovered).convert('L')
    return ImageChops.subtract(from_blueprint, from_uncovered).point(lambda v: ON if v > SHOWN else 0)
