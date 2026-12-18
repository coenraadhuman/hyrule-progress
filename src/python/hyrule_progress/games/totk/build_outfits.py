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
import io
import time
from pathlib import Path

from ...core import jsonfile
from . import gamefiles
from .armory import Armory
from .outfitsources import UNREADABLE, Places, Sources, shop_lists
from .paths import ASSETS

OUT = ASSETS / 'outfits.json'
ICON_SIZE = 96  # px; shown at 44 css px in the list and 112 when open
ICON_QUALITY = 88


def icon_webp(rf, path):
    """An inventory picture (a BNTX texture) as a WebP of at most ICON_SIZE."""
    from PIL import Image

    from ...core import texture

    data = rf.read(path)
    w, h, bgra, _ = texture.decode_texture(data, data.find(b'BRTI'))
    img = Image.frombytes('RGBA', (w, h), bgra, 'raw', 'BGRA')
    img.thumbnail((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, 'WEBP', quality=ICON_QUALITY, method=6)
    return buf.getvalue()


def write_icons(rf, pieces, out_dir, log):
    """The inventory picture of each piece (UI/Tex/Icon/<actor>.bntx.zs) as <piece id>.webp. Sets piece['icon']."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for p in (p for p in pieces if f'UI/Tex/Icon/{p["id"]}.bntx.zs' in rf.files):
        try:
            (out_dir / f'{p["id"]}.webp').write_bytes(icon_webp(rf, f'UI/Tex/Icon/{p["id"]}.bntx.zs'))
            p['icon'] = True
        except (*UNREADABLE, OSError) as e:  # the list still works without the picture
            log(f'outfits: no icon for {p["id"]}: {type(e).__name__}: {e}')
    log(f'outfits: {sum(1 for p in pieces if p.get("icon"))} icons -> {out_dir}')


def by_set(pieces):
    """The pieces in sets, each set where its first piece is in the game's order."""
    sets = {}
    for p in pieces:
        sets.setdefault(p['set'], []).append(p)
    return [{'name': k, 'pieces': v} for k, v in sorted(sets.items(), key=lambda kv: kv[1][0]['sort'])]


def build(rf, found, out=OUT, lang='USen', log=print):
    """Write outfits.json: every armor piece and where to get it. `found`: what the map data build found."""
    text = rf.messages(lang)
    armory = Armory(rf, text)
    pieces = armory.pieces()
    sources = Sources(armory, Places(rf, text, found.map_data), text.file('ActorMsg/Npc'), pieces)
    sources.add_shops(shop_lists(rf, log), found.placed)
    sources.add_chests(found.map_data)
    sources.sort()
    write_icons(rf, pieces, Path(out).parent / 'outfiticons', log)
    data = {'lang': lang, 'built': int(time.time()), 'sets': by_set(pieces)}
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
