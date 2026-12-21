"""What both games share of working out what a tower uncovers: which pixels of a tower's own version of a tile
look like the uncovered map rather than the blueprint."""

from PIL import Image

from hyrule_progress.core import regions

BLUEPRINT, MAPPED = (0, 0, 200), (200, 160, 90)


def test_a_pixel_is_the_towers_where_its_version_looks_like_the_uncovered_map():
    blueprint, uncovered = Image.new('RGB', (2, 1), BLUEPRINT), Image.new('RGB', (2, 1), MAPPED)
    own = blueprint.copy()
    own.putpixel((1, 0), MAPPED)

    mask = regions.shown(own, blueprint, uncovered)

    assert [mask.getpixel((x, 0)) for x in range(2)] == [0, regions.ON]


def test_a_pixel_the_same_in_the_blueprint_and_the_uncovered_map_is_no_towers():
    same = Image.new('RGB', (1, 1), MAPPED)

    assert regions.shown(same, same, same).getpixel((0, 0)) == 0
