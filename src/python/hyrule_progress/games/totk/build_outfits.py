"""Build assets/outfits.json from your own Tears of the Kingdom game files (TotK Recomp's romfs folder).

    uv run python -m hyrule_progress.games.totk.build_outfits [--romfs <TotK Recomp folder>\\romfs] [--lang USen]

Every armor piece (RSDB/PouchActorInfo, PouchCategory Armor) with its upgrade levels (ArmorNextRankActor: each
Great Fairy upgrade is its own actor), the materials and rupees each upgrade takes (the actor pack's
EnhancementMaterial), its set (ArmorParam SeriesName) and effect, and where to get it, all from the game files:
  - shops: the ShopParam goods lists in the shopkeepers' and Bargainer statues' actor packs, placed where those
    actors stand on the map;
  - treasure chests with armor inside (the armor chests of map_data.json, which say what they hold).
The save has an IsGet.<actor> flag per piece and level, and the inventory (Pouch.Armor / Pouch.Material).
"""

import argparse
import time
from pathlib import Path

from ...core import icons, jsonfile, outfiticons
from ...core.outfiticons import Pictures
from ...core.outfitsets import by_series
from . import gamefiles
from .armory import Armory
from .outfitsources import Sources, places, shop_lists
from .paths import ASSETS

OUT = ASSETS / 'outfits.json'


def inventory_pictures(rf):
    """Where the inventory pictures are: UI/Tex/Icon/<actor>.bntx.zs, a BNTX texture."""

    def path(actor):
        rel = f'UI/Tex/Icon/{actor}.bntx.zs'
        return rel if rel in rf.files else None

    def read(rel):
        data = rf.read(rel)
        return icons.image(data, data.find(b'BRTI'))

    return Pictures(path, read)


def build(rf, found, out=OUT, lang='USen', log=print):
    """Write outfits.json: every armor piece and where to get it. `found`: what the map data build found."""
    text = rf.messages(lang)
    armory = Armory(rf, text)
    pieces = armory.pieces()
    sources = Sources(armory, places(rf, text, found.map_data), text.file('ActorMsg/Npc'), pieces)
    sources.add_shops(shop_lists(rf, log), found.placed)
    sources.add_chests(found.map_data)
    sources.sort()
    outfiticons.write(inventory_pictures(rf), pieces, Path(out).parent / 'outfiticons', log)
    data = {'lang': lang, 'built': int(time.time()), 'sets': by_series(pieces)}
    jsonfile.write(out, data)
    nosrc = [p['name'] for p in pieces if not p['sources']]
    log(f'outfits: {len(pieces)} pieces in {len(data["sets"])} sets; no source for {len(nosrc)}: {", ".join(nosrc)}')
    return data


def main():
    from . import build_mapdata
    from .build_quests import DEFAULT_ROMFS

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--romfs', help='TotK Recomp romfs folder (default: TOTK_DIR or <drive>:\\Games\\TotK\\romfs)')
    ap.add_argument('--out', default=str(OUT))
    ap.add_argument('--lang', default='USen')
    a = ap.parse_args()
    romfs = Path(a.romfs) if a.romfs else next((p for p in DEFAULT_ROMFS if (p / 'index.json').exists()), None)
    if not romfs or not (romfs / 'index.json').exists():
        ap.error('romfs folder not found; pass --romfs')
    rf = gamefiles.Romfs(romfs)
    found = build_mapdata.build(rf, ASSETS / 'map_data.json', lang=a.lang)  # first: it reads where shops are
    build(rf, found, a.out, a.lang)


if __name__ == '__main__':
    main()
