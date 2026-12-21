"""Build assets/map_data.json from your own Breath of the Wild game files (Savage Wind's extracted folder).

    uv run python -m hyrule_progress.games.botw.build_mapdata \\
        --extracted <Savage Wind data folder>\\extracted [--lang USen]

Everything the map shows comes from the game files: the location markers and Korok list of
Map/MainField/Static.smubin, the actors placed in the 80 map sections (Map/MainField/<A-J>-<1-8>_Static and
_Dynamic), the save-data flag list (GameData/gamedata.ssarc) and the names in Pack/Bootup_<lang>.pack.
Each object carries the CRC32 of the save flag that says it's done (`completion_hash`).
"""

import collections
import re
import time
from pathlib import Path
from typing import Any

from ...core import jsonfile
from ...core.rails import route
from ...core.services import Service, services
from ...core.spots import dist, pos
from . import cli, droptables, gamefiles
from .gamefiles import crc
from .koroks import KorokPuzzles, koroks
from .mapactors import ActorNames, PlacedActors
from .mapplaces import Markers, nearest_place, region_names
from .mapsections import Links, dlc_adds, placed_actors, rail_points, static_doc
from .paths import ASSETS
from .shrineseals import ShrineSeals

OUT = ASSETS / 'map_data.json'

# Captured Memories: the 13 spots are RememberTag actors named after the cutscene they play (Demo126_0 ... Demo138_0;
# IsPlayed_<name> is set once it's recalled), in the album's order: photo N is UI/Album/pict_<NNN>.jpg, the place it
# shows LayoutMsg/AppAlbum_00 label <NNNN> (the 13th has no photo). The titles are in the memory list of
# LayoutMsg/PauseMenu_00, where the Champions' memories sit in between: these labels are the 13 in album order.
MEMORIES = [f'Demo{n}_0' for n in range(126, 139)]
MEMORY_TITLES = ['0043', '0044', '0045', '0047', '0048', '0049', '0051', '0052', '0053', '0054', '0055', '0056', '0057']


def memories(rf, objs, text, flags, photo_dir):
    """The memory spots, with their album photo copied into `photo_dir` (served next to the map data). The 13th
    (`last`) is the one the twelve lead to."""
    spots = {o.get('UniqueName'): o for o in objs if o['UnitConfigName'] == 'RememberTag'}
    titles, places = text.file('LayoutMsg/PauseMenu_00'), text.file('LayoutMsg/AppAlbum_00')
    out = []
    for i, demo in enumerate(MEMORIES):
        o = spots.get(demo)
        if not o or f'IsPlayed_{demo}' not in flags:
            continue
        at = (o.get('!Parameters') or {}).get('TraversePos') or o['Translate']  # where the memory comes back
        entry = {
            'internal_name': demo,
            'display_name': titles.get(MEMORY_TITLES[i]) or demo,
            'number': i + 1,
            'position': pos(at),
            'completion_hash': crc(f'IsPlayed_{demo}'),
        }
        photo = f'UI/Album/pict_{i:03d}.jpg'
        if i == len(MEMORIES) - 1:
            entry['last'] = True
        elif rf.exists(photo):
            photo_dir.mkdir(parents=True, exist_ok=True)
            (photo_dir / f'{demo}.jpg').write_bytes(rf.read(photo, dlc=False))
            entry['photo'] = f'{demo}.jpg'
            if places.get(f'{i:04d}'):
                entry['place'] = places[f'{i:04d}']
        out.append(entry)
    return out


# Places to use, not to find (core.services): every Goddess Statue variant (TwnObj_GoddesStatue_A_02, ...) and the
# cooking pots, lit or not at the start (InitBurnState): a statue can be several actors, a pot placed twice.
SERVICES = (
    Service(r'TwnObj_GoddesStatue_.*', 'goddess_statues', same=15, named=True),
    Service(r'Item_CookSet', 'cooking_pots', same=2),
)


# The dragons (Farosh, Dinraal, Naydra): placed as Enemy_Dragon_<kind>, parked under the map, and flown along the
# rails named Dragon_<kind>_... (their routes, from where each rises). The parts they drop: each dragon's AI program
# names its tables in the shared drop table (Actor/DropTable/Enemy_Dragon.bdrop). Not tracked: they fly every day.
DRAGON = re.compile(r'Enemy_Dragon_([A-Za-z]+)')
DRAGON_RAIL = 'Dragon_{}_'
SAME_POINT = 5  # m: where one piece of a route ends and the next starts


def _strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from _strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from _strings(x)


def dragon_drops(rf, actor):
    """The items a dragon drops: the tables of its drop table its AI program names. [] when the files differ."""
    files = droptables.pack(rf, actor)
    try:
        ai = gamefiles.aamp(files[f'Actor/AIProgram/{actor}.baiprog'])
    except KeyError, ValueError:
        return []
    named = droptables.tables(files)
    found = (item for name in _strings(ai) for item in named.get(name, []))
    return list(dict.fromkeys(found))


def dragon_starts(routes):
    """Where a dragon's route begins: each piece's start that no other piece ends at. A route without one (Naydra
    circles Mount Lanayru) begins at its highest point, the spring on the top."""
    starts = [r[0] for r in routes if not any(dist(r[0], o[-1]) < SAME_POINT for o in routes if o is not r)]
    return starts or [max((p for r in routes for p in r), key=lambda p: p[1])]


def dragons(rf, objs, rails, actor_name, nearest_place):
    kinds = sorted({m.group(1) for o in objs for m in [DRAGON.fullmatch(o['UnitConfigName'])] if m})
    # the ground under a spot: the height of the nearest placed actor at or below it (a dragon rises from a lake
    # under the cliffs around it)
    grid = collections.defaultdict(list)
    for o in objs:
        t = o.get('Translate')
        if t is not None:
            grid[int(t[0] // 64), int(t[2] // 64)].append(t)

    def ground(t):
        near = [
            q
            for dx in (-1, 0, 1)
            for dz in (-1, 0, 1)
            for q in grid.get((int(t[0] // 64) + dx, int(t[2] // 64) + dz), ())
            if -100 < q[1] <= t[1] + 10
        ]  # (not the dragons themselves, parked under the map)
        return min(near, key=lambda q: (q[0] - t[0]) ** 2 + (q[2] - t[2]) ** 2)[1] if near else t[1]

    out = []
    for kind in kinds:
        own = [r for r in rails.values() if str(r.get('UniqueName') or '').startswith(DRAGON_RAIL.format(kind))]
        routes = [[q['Translate'] for q in r['RailPoints']] for r in own if len(r.get('RailPoints') or ()) > 1]
        if not routes:
            continue  # (a dragon without a route of its own, like Naydra under Malice)
        actor = f'Enemy_Dragon_{kind}'
        drops = [actor_name(i) for i in dragon_drops(rf, actor)]
        path = [route(points) for points in map(rail_points, own) if points]
        for i, t in enumerate(dragon_starts(routes)):
            e = {
                'display_name': actor_name(actor) or kind,
                'actor': actor,
                'kind': kind,
                'position': pos([t[0], ground(t), t[2]]),
                'place': nearest_place(t),
                'drops': [d for d in drops if d],
            }
            if i == 0:
                e['route'] = path  # (drawn once per dragon)
            out.append(e)
    return out


def build(rf, out=OUT, lang='USen', log=print):
    text, lang = rf.messages(lang)
    places = text.file('StaticMsg/LocationMarker')
    dungeons = text.file('StaticMsg/Dungeon')  # shrine names and their trial subtitles (DungeonNNN_sub)
    flags = rf.flags()
    log(f'map data: {len(flags)} save flags')
    static = static_doc(rf)
    rails = {}
    objs = placed_actors(rf, log, rails=rails)
    log(f'map data: {len(objs)} placed actors')
    dlc = dlc_adds(rf, static, objs)
    monuments = text.file('EventFlowMsg/FldObj_RockZoraRelief_A_M_01_ma')  # every monument's text
    actor_name = ActorNames(text.folder('ActorType'))

    data = {
        k: []
        for k in (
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
    }

    # ---- location markers: shrines, towers, Divine Beasts, villages, stables and other places
    links = Links(objs)  # (who links to what: for the Korok puzzles, the chest and shrine hints)
    seals = ShrineSeals(rf, objs, links, text)
    data.update(Markers(places, dungeons, flags, seals, dlc.markers).entries(static))

    data['koroks'] = koroks(static, flags, KorokPuzzles(links, objs, rails))

    # ---- placed actors: Great Fairies, bosses, Lynels, treasure chests
    data.update(PlacedActors(actor_name, flags, links, monuments, dlc.actors).entries(objs))
    data: dict[str, Any] = {
        k: [o for o in v if o.get('completion_hash') is not None or k in ('lynels', 'horse_gods')]
        for k, v in data.items()
    }
    near = nearest_place(static, places)
    placed = ((o['UnitConfigName'], o.get('Translate')) for o in objs)
    data.update(services(placed, SERVICES, near))
    data['dragons'] = dragons(rf, objs, rails, actor_name, near)
    data['memories'] = memories(rf, objs, text, flags, Path(out).parent / 'memories')
    data['region_names'] = region_names(rf, places)  # text on the map, not markers: nothing to track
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
