"""Build assets/map_data.json (collectibles, places, bosses) from your own TotK Recomp game files.

    uv run python -m hyrule_progress.games.totk.build_mapdata [--romfs <TotK Recomp install>\\romfs] [--lang USen]

Everything comes from the game's own indexes and placement data:
- Banc/<Field>/LocationArea: shrines, lightroots, caves (+ Bubbul frogs), wells, chasms, named places
- Banc/MainField/HiddenKorok: Korok seeds and Korok friends (by instance ID); the puzzle type is the Korok
  actor's HideType, routes come from the puzzle actors (flowers, race start blocks, Korok friends' pairs)
- Banc/<Field>/<section>_Static|Dynamic, Sky, Cave, DeepHole: bosses and Lynels, treasure chests (by what's
  inside: Sage's Wills, old maps, Yiga schematics, armor, the rest), Addison's signboards, the Dragon Tears
  and the Great Fairies
- RSDB/PouchActorInfo: which armor an old map leads to; Banc/MinusField/TreasureMap
- Pack/Bootup: what lights the Depths map around the Lightroots (depthsmask)
- Mals/<lang>: names
Save flags are murmur3 hashes of '<Prefix>.<instance ID or name>' (see docs/PROGRESS.md); the flag names of
the Dragon Tears (Complete_DragonTearsNN), Skyview Towers (IsOpenCannon.TowerNN) and Great Fairies
(IsAppear_DressFairy_NN) are the ones the game's event flows set. Opened chests are in the save's GUID list.
"""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from ...core import jsonfile
from ...core.services import services
from . import depthsmask, gamefiles
from .build_quests import quest_table
from .gamedata import GameData
from .gamefiles import basename
from .koroks import koroks
from .landmarks import Givers, schema_givers, schema_stones
from .mapactors import SERVICES, Placement
from .mapplaces import FIELDS, LocationIndex, place_name
from .paths import ASSETS

OUT = ASSETS / 'map_data.json'
DATA_KEYS = [
    'shrines',
    'lightroots',
    'hidden_koroks',
    'carry_koroks',
    'bubbuls',
    'locations',
    'caves',
    'wells',
    'chasms',
    'skyview_towers',
    'great_fairies',
    'stables',
    'tech_labs',
    'horse_gods',
    'hinoxes',
    'taluses',
    'moldugas',
    'flux_constructs',
    'froxes',
    'gleeoks',
    'lynels',
    'old_maps',
    'sages_wills',
    'addison_signposts',
    'schema_stones',
    'yiga_schematics',
    'dragon_tears',
    'armor_chests',
    'treasure_chests',
    'goddess_statues',
    'cooking_pots',
    'dragons',
]


@dataclass(frozen=True)
class Found:
    """What the map data build found: map_data.json's objects, and where the shopkeepers and Bargainer statues
    stand ({actor: [positions]}, for build_outfits: the placement data is only read once)."""

    map_data: dict
    placed: dict


def build(rf, out=OUT, lang='USen', log=print):
    """Write map_data.json from the game files `rf`, and say what was found."""
    game = GameData(rf, lang)
    data = {k: [] for k in DATA_KEYS}
    log('Reading the location index…')
    index = LocationIndex(data, game.places)
    for field in FIELDS:
        index.read(rf, field)
    log('Reading Koroks…')
    hidden = gamefiles.byml(rf.read('Banc/MainField/HiddenKorok/MainField.hiddenkorok.byml.zs'))
    log('Reading placement data…')
    placement = Placement(data, game)
    placement.read(rf)
    data['hidden_koroks'], data['carry_koroks'] = koroks(hidden, placement.puzzles)
    placement.landmarks.add(index.tear_areas)
    quests = {basename(row['__RowId']): row for row in quest_table(rf)[0]}
    data['schema_stones'] = schema_stones(game, schema_givers(rf), Givers(placement.shops, quests).spot)
    data.update(services(placement.services, SERVICES, lambda t: place_name(data, t)))
    data['dragons'] = placement.dragons.found(rf, game)
    depthsmask.add(data, rf)
    jsonfile.write(out, data)
    log(f'map data: { {k: len(v) for k, v in data.items()} }')
    return Found(data, placement.shops)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--romfs', required=True)
    ap.add_argument('--out', default=str(OUT))
    ap.add_argument('--lang', default='USen')
    args = ap.parse_args()
    if not (Path(args.romfs) / 'index.json').is_file():
        sys.exit('Not a TotK Recomp romfs folder (no index.json).')
    build(gamefiles.Romfs(args.romfs), args.out, args.lang)


if __name__ == '__main__':
    main()
