"""Build assets/outfits.json from your own Breath of the Wild game files (Savage Wind's extracted folder).

    uv run python -m hyrule_progress.games.botw.build_outfits \\
        --extracted <Savage Wind data folder>\\extracted [--lang USen]

Every armor piece with its upgrade levels, set and effect (armory.py), where to get it (outfitsources.py) and its
inventory picture, all from the game files. The save has an IsGet_<actor> flag per piece and level, and the
inventory (PorchItem) with counts.
"""

import time
from pathlib import Path

from ...core import icons, jsonfile, outfiticons, texture
from ...core.outfiticons import Pictures
from ...core.outfitsets import by_series
from . import cli, eventflows
from .armory import Armory
from .build_quests import logged_names, quest_list
from .mapsections import placed_actors
from .outfitfiles import amiibo_drops, shop_lists, shrine_chests
from .outfitsources import Landmarks, Sources
from .paths import ASSETS

OUT = ASSETS / 'outfits.json'


def inventory_pictures(rf):
    """Where the inventory pictures are: UI/StockItem/<actor>.sbitemico, a BFRES with one RGBA texture (dyed colours
    are separate <actor>.NN files, left out)."""

    def path(actor):
        rel = f'UI/StockItem/{actor}.sbitemico'
        return rel if rf.exists(rel) else None

    def read(rel):
        data = rf.read(rel)
        bntx = data[data.find(b'BNTX') :]
        return icons.image(bntx, texture.textures(bntx)[0][1])

    return Pictures(path, read)


def build(rf, out=OUT, lang='USen', log=print, objs=None):
    """Write outfits.json: every armor piece and where to get it. `objs`: the placed actors, when already read."""
    text, lang = rf.messages(lang)
    armory = Armory(rf, text)
    sources = Sources(armory, Landmarks(rf, text), placed_actors(rf, log=lambda m: None) if objs is None else objs)
    sources.add_shops(shop_lists(rf, log))
    sources.add_chests(shrine_chests(rf), text.file('StaticMsg/Dungeon'))
    sources.add_gifts(eventflows.armor_gifts(rf), logged_names(quest_list(rf), text))
    sources.add_amiibo(amiibo_drops(rf, armory.actors))
    sources.sort()
    pieces = [p for p in sources.pieces if rf.aoc or not p.get('dlc')]  # (the DLC's can't be had without it)
    outfiticons.write(inventory_pictures(rf), pieces, Path(out).parent / 'outfiticons', log)
    data = {'lang': lang, 'built': int(time.time()), 'sets': by_series([_without_icon(p) for p in pieces])}
    jsonfile.write(out, data)
    nosrc = [p['name'] for p in pieces if not p['sources']]
    log(f'outfits: {len(pieces)} pieces in {len(data["sets"])} sets; no source for {len(nosrc)}: {", ".join(nosrc)}')
    return data


def _without_icon(piece):
    piece.pop('iconActor', None)
    return piece


def main():
    cli.run(__doc__, build, OUT)


if __name__ == '__main__':
    main()
