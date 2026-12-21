"""Where each Skyview Tower's mask lies on the map, found from made-up versions of the map's tiles."""

from PIL import Image

from hyrule_progress.core.regions import ON
from hyrule_progress.games.totk import towerregions

PX = 4  # the made-up tiles' size
BLUEPRINT, MAPPED = (0, 0, 200), (200, 160, 90)
TILE = 'UI/Map/MainField/G_{:02d}-{:02d}_03_{}.bntx.zs'


def tile(mapped: tuple[int, int, int, int] | None = None) -> Image.Image:
    """A blueprint tile, mapped in the box `mapped`."""
    img = Image.new('RGB', (PX, PX), BLUEPRINT)
    if mapped:
        img.paste(MAPPED, mapped)
    return img


LEFT, ALL = (0, 0, PX // 2, PX), (0, 0, PX, PX)
# Tile 3-2 is the first tower's on its left and the second's on its right; tile 4-2 is all the second's.
VERSIONS = {
    TILE.format(3, 2, 'FF'): tile(),
    TILE.format(3, 2, 'TF'): tile(LEFT),
    TILE.format(3, 2, 'FT'): tile((PX // 2, 0, PX, PX)),
    TILE.format(3, 2, 'TT'): tile(ALL),
    TILE.format(4, 2, 'F'): tile(),
    TILE.format(4, 2, 'T'): tile(ALL),
}


def second_tower() -> Image.Image:
    """The second tower's mask: the right half of one tile and all of the next, two tiles wide."""
    mask = Image.new('L', (2 * PX, PX))
    mask.paste(ON, (PX // 2, 0, 2 * PX, PX))
    return mask


def test_each_tiles_versions_are_found_by_their_letters_in_the_world_state_A():
    paths = [
        'UI/Map/MainField/G_03-02_03_FT.bntx.zs',
        'UI/Map/MainField/S_03-02_03_FT_A.bntx.zs',
        'UI/Map/MainField/S_03-02_03_FT_B.bntx.zs',
        'UI/Map/MainField/S_03-02_03_FT.bntx.zs',  # a version with fewer parts: an overlay
        'UI/Map/MainField/S_03-02_02_FT_A.bntx.zs',  # another detail level
        'UI/Map/MainField/U_03-02_03.bntx.zs',  # the Depths: no letters
    ]

    assert towerregions.tile_versions(paths, 'G') == {(3, 2): {'FT': paths[0]}}
    assert towerregions.tile_versions(paths, 'S') == {(3, 2): {'FT': paths[1]}}


def test_each_towers_mask_is_named_by_its_number():
    paths = ['UI/Map/MainFieldOpenMask/G_OpenMask_07.bntx.zs', 'UI/Map/MainFieldOpenMask/G_Other.bntx.zs']

    assert towerregions.tower_masks(paths) == {'Tower07': paths[0]}


def test_a_mask_lies_where_the_tiles_versions_show_its_shape():
    versions = towerregions.tile_versions(VERSIONS, 'G')

    regions = towerregions.regions(versions, VERSIONS.__getitem__, {'Tower02': second_tower()})

    mask = regions['Tower02']
    assert mask.size == (12 * PX, 10 * PX)
    assert mask.crop((3 * PX, 2 * PX, 5 * PX, 3 * PX)).tobytes() == second_tower().tobytes()
    assert mask.getbbox() == (3 * PX + PX // 2, 2 * PX, 5 * PX, 3 * PX)


def test_a_tile_missing_a_version_tells_nothing_of_where_masks_lie():
    versions = {(3, 2): {'TF': 'one', 'TT': 'two'}}

    assert towerregions.regions(versions, VERSIONS.__getitem__, {'Tower02': second_tower()}) == {}
