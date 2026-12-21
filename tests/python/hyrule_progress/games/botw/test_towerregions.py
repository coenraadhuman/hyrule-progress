"""Which Sheikah Tower uncovers each part of the map, worked out from made-up versions of the map's tiles."""

from PIL import Image

from hyrule_progress.games.botw import towerregions

PX = 4  # the made-up tiles' size
BLUEPRINT, MAPPED = (0, 0, 200), (200, 160, 90)
LEFT, RIGHT = (0, 0, PX // 2, PX), (PX // 2, 0, PX, PX)


def tile(mapped: tuple[int, int, int, int] | None = None, everything: bool = False) -> Image.Image:
    """A blueprint tile, mapped in the box `mapped` (or all of it)."""
    img = Image.new('RGB', (PX, PX), MAPPED if everything else BLUEPRINT)
    if mapped:
        img.paste(MAPPED, mapped)
    return img


def two_towers(col: int, row: int, suffix: str) -> Image.Image:
    """Tile A-0 is Tabantha's (bit 1) on its left and Gerudo's (bit 2) on its right; every other tile is one tower's."""
    halves = {'_2': LEFT, '_4': RIGHT}
    if (col, row) == (1, 0) and suffix in halves:
        return tile(halves[suffix])
    return tile(everything=suffix == '')


def mapped(img: Image.Image) -> list[list[int]]:
    """Each pixel of a mask: 1 where it uncovers the map."""
    return [[1 if img.getpixel((x, y)) else 0 for x in range(img.width)] for y in range(img.height)]


def region(img: Image.Image, col: int, row: int) -> list[list[int]]:
    return mapped(img.crop((col * PX, row * PX, (col + 1) * PX, (row + 1) * PX)))


ALL, NONE = [[1] * PX] * PX, [[0] * PX] * PX
HALF_LEFT = [[1] * (PX // 2) + [0] * (PX // 2)] * PX


def test_a_tiles_towers_are_the_bits_of_its_versions_names():
    names = [
        'UI/MapTex/MainField/MapTex2_A-4.sbmaptex',
        'UI/MapTex/MainField/MapTex2_A-4_0.sbmaptex',
        'UI/MapTex/MainField/MapTex2_A-4_2.sbmaptex',
        'UI/MapTex/MainField/MapTex2_A-4_16384.sbmaptex',
        'UI/MapTex/MainField/MapTex2_A-4_16386.sbmaptex',
        'UI/MapTex/MainField/MapTex2_I-3_1024-1.sbmaptex',  # a town's building stage, not a tower
        'UI/MapTex/MainField/MapTex2_B-0_0.sbmaptex',
        'UI/MapTex/MainField/MapTex1_C-0_8.sbmaptex',  # another detail level
    ]

    assert towerregions.tile_towers(names) == {(1, 4): 0b100000000000010, (2, 0): 0}


def test_a_tiles_parts_go_to_the_towers_whose_version_shows_them_mapped():
    masks = towerregions.regions({(1, 0): 0b110}, two_towers)

    assert set(masks) == {'Tower02', 'Tower03'}
    assert masks['Tower02'].size == (12 * PX, 10 * PX)
    assert region(masks['Tower02'], 1, 0) == HALF_LEFT
    assert region(masks['Tower03'], 1, 0) == [row[::-1] for row in HALF_LEFT]
    assert region(masks['Tower02'], 2, 0) == NONE


def test_a_one_tower_tile_is_the_tower_its_neighbours_edge_belongs_to():
    masks = towerregions.regions({(1, 0): 0b110, (2, 0): 0}, two_towers)

    assert region(masks['Tower03'], 2, 0) == ALL
    assert region(masks['Tower02'], 2, 0) == NONE


def test_one_tower_tiles_take_their_tower_from_each_other_in_turn():
    masks = towerregions.regions({(1, 0): 0b110, (2, 0): 0, (2, 1): 0, (3, 1): 0}, two_towers)

    assert [region(masks['Tower03'], *t) for t in ((2, 1), (3, 1))] == [ALL, ALL]


def test_a_one_tower_tile_with_no_tower_beside_it_is_left_out():
    masks = towerregions.regions({(1, 0): 0b110, (5, 5): 0}, two_towers)

    assert all(region(m, 5, 5) == NONE for m in masks.values())


def test_no_tile_of_two_towers_means_no_regions():
    assert towerregions.regions({(5, 5): 0}, two_towers) == {}
