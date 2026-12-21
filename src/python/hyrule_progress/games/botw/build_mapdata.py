"""Build assets/map_data.json from your own Breath of the Wild game files (Savage Wind's extracted folder).

    uv run python -m hyrule_progress.games.botw.build_mapdata \\
        --extracted <Savage Wind data folder>\\extracted [--lang USen]

Everything the map shows comes from the game files: the location markers and Korok list of
Map/MainField/Static.smubin, the actors placed in the 80 map sections (Map/MainField/<A-J>-<1-8>_Static and
_Dynamic), the save-data flag list (GameData/gamedata.ssarc) and the names in Pack/Bootup_<lang>.pack.
Each object carries the CRC32 of the save flag that says it's done (`completion_hash`).
"""

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ...core import jsonfile
from ...core.services import Service, services
from . import cli
from .dragons import Dragons
from .koroks import KorokPuzzles, koroks
from .mapactors import ActorNames, PlacedActors
from .mapplaces import Markers, nearest_place, region_names
from .mapsections import DlcAdds, Links, dlc_adds, placed_actors, static_doc
from .memories import Memories
from .paths import ASSETS
from .shrineseals import ShrineSeals

OUT = ASSETS / 'map_data.json'

# The kinds of place the save tracks, in map_data's order; an entry without its save flag is left out, but for the
# kinds with none of their own
TRACKED = (
    'koroks',
    'shrines',
    'towers',
    'divine_beasts',
    'locations',
    'great_fairies',
    'hinoxes',
    'taluses',
    'moldugas',
    'lynels',
    'armor_chests',
    'treasure_chests',
    'tech_labs',
    'stables',
    'horse_gods',
    'zora_monuments',
)
UNFLAGGED = ('lynels', 'horse_gods')

# Places to use, not to find (core.services): every Goddess Statue variant (TwnObj_GoddesStatue_A_02, ...) and the
# cooking pots, lit or not at the start (InitBurnState): a statue can be several actors, a pot placed twice.
SERVICES = (
    Service(r'TwnObj_GoddesStatue_.*', 'goddess_statues', same=15, named=True),
    Service(r'Item_CookSet', 'cooking_pots', same=2),
)


@dataclass(frozen=True)
class Sources:
    """What the map is built from, read once: the game's files and text, its save flags, Static.smubin, the placed
    actors and their rails, and what only the DLC adds."""

    rf: Any
    text: Any
    flags: Any
    static: dict
    objs: list
    rails: dict
    dlc: DlcAdds


@dataclass(frozen=True)
class Names:
    """The game's names: places (StaticMsg/LocationMarker), shrines and their trial subtitles (StaticMsg/Dungeon,
    DungeonNNN_sub), every Zora monument's text, and actors."""

    places: dict
    dungeons: dict
    monuments: dict
    actor: ActorNames


def read(rf, text, log):
    flags = rf.flags()
    log(f'map data: {len(flags)} save flags')
    static = static_doc(rf)
    rails = {}
    objs = placed_actors(rf, log, rails=rails)
    log(f'map data: {len(objs)} placed actors')
    return Sources(rf, text, flags, static, objs, rails, dlc_adds(rf, static, objs))


def names(text):
    monuments = text.file('EventFlowMsg/FldObj_RockZoraRelief_A_M_01_ma')
    actors = ActorNames(text.folder('ActorType'))
    return Names(text.file('StaticMsg/LocationMarker'), text.file('StaticMsg/Dungeon'), monuments, actors)


def tracked(src, said):
    """The places a save tracks: the location markers' (shrines, towers, Divine Beasts, villages, stables), the
    Koroks and the placed actors' (Great Fairies, bosses, Lynels, treasure chests, ...)."""
    links = Links(src.objs)  # (who links to what: for the Korok puzzles, the chest and shrine hints)
    seals = ShrineSeals(src.rf, src.objs, links, src.text)
    found = Markers(said.places, said.dungeons, src.flags, seals, src.dlc.markers).entries(src.static)
    found['koroks'] = koroks(src.static, src.flags, KorokPuzzles(links, src.objs, src.rails))
    found |= PlacedActors(said.actor, src.flags, links, said.monuments, src.dlc.actors).entries(src.objs)
    return {k: [o for o in found[k] if o.get('completion_hash') is not None or k in UNFLAGGED] for k in TRACKED}


def untracked(src, said, photo_dir):
    """What the map shows but a save doesn't track: services, dragons, the Captured Memories (theirs is the album's
    flag) and the map's own names."""
    near = nearest_place(src.static, said.places)
    placed = ((o['UnitConfigName'], o.get('Translate')) for o in src.objs)
    return {
        **services(placed, SERVICES, near),
        'dragons': Dragons(src.rf, said.actor, near).entries(src.objs, src.rails),
        'memories': Memories(src.rf, src.text, src.flags).entries(src.objs, photo_dir),
        'region_names': region_names(src.rf, said.places),  # text on the map, not markers: nothing to track
    }


def build(rf, out=OUT, lang='USen', log=print):
    text, lang = rf.messages(lang)
    src, said = read(rf, text, log), names(text)
    data: dict[str, Any] = tracked(src, said) | untracked(src, said, Path(out).parent / 'memories')
    # (built: a new URL for the memory photos after a rebuild; dlc: whether the DLC was found)
    data['meta'] = {'lang': lang, 'built': int(time.time()), 'dlc': bool(rf.aoc)}
    jsonfile.write(out, data)
    summary = ', '.join(f'{k} {len(v)}' for k, v in data.items() if k != 'meta')
    log(f'map data: {summary}')
    return data


def main():
    cli.run(__doc__, build, OUT)


if __name__ == '__main__':
    main()
