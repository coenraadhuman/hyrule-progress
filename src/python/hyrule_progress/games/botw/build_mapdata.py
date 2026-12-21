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
from .mapsections import Links, dlc_adds, placed_actors, rail_points, static_doc
from .paths import ASSETS

OUT = ASSETS / 'map_data.json'

# Location marker icons that are a place you discover (shops sit inside towns and get no marker here)
PLACE_ICONS = {'Village', 'Hatago', 'CheckPoint', 'Labo', 'Castle', 'StartPoint', None}
# Placed enemies tracked once each (the DLC's monster medals keep a flag per actor: MainField_IsDefeat_<actor>_<id>)
BOSSES = (('Enemy_Giant', 'hinoxes'), ('Enemy_Golem', 'taluses'), ('Enemy_Sandworm', 'moldugas'))


def place_kind(m):
    """What sort of place a location is, for the zoom level its name shows from on the map (src/web/games/botw/game.ts
    PLACE_TIERS): the marker's icon (Village, Castle, Hatago = stable, Labo, CheckPoint, StartPoint; Kingdom = the one
    icon-less marker, "Hyrule Kingdom"), or for the plain name pointers 'Spot' (ShowLevel 4) / 'Detail' (8: the
    castle's rooms, small bridges), as the game shows them when zoomed in."""
    if 'ShowLevel' in m or 'PointerType' in m:
        return 'Detail' if (m.get('ShowLevel') or 0) > 4 else 'Spot'
    return m.get('Icon') or 'Kingdom'


# The game map's own names for regions, lakes, mountains and forests (Map/MainField/Location.smubin): MessageID (its
# text is in StaticMsg/LocationMarker), ShowLevel (the map zoom it shows at: 1 the whole map ... 8 close up) and Type
# (0 water, 3 lava, 4 forest, 5 land, 6 region, 7 mountain). The game repeats a name along a long river or meadow:
# one within NAME_REPEAT metres of the same name is left out.
NAME_REPEAT = 700
NAME_KINDS = {0: 'water', 3: 'lava', 4: 'forest', 5: 'land', 6: 'region', 7: 'mountain'}


def region_names(rf, places):
    try:
        doc = gamefiles.byml(rf.pack('Pack/Bootup.pack', dlc=False)['Map/MainField/Location.smubin'])
    except KeyError:
        return []
    out, seen = [], {}
    for m in doc:
        name = places.get(m.get('MessageID') or '')
        if not name or 'Translate' not in m:
            continue
        p = pos(m['Translate'])
        if any(abs(p['x'] - q['x']) + abs(p['z'] - q['z']) < NAME_REPEAT for q in seen.get(name, ())):
            continue
        seen.setdefault(name, []).append(p)
        out.append(
            {'name': name, 'level': m.get('ShowLevel', 4), 'kind': NAME_KINDS.get(m.get('Type'), 'land'), 'position': p}
        )
    return out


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


ZORA_MONUMENT = re.compile(r'FldObj_RockZoraRelief_A_M_(\d\d)_ma')  # ZoraRelief_Check_NN: monument NN was read


# ---- hints: how a chest is hidden, what keeps a shrine hidden or sealed. Keys, worded by the page (src/web/core/i18n
# and src/web/games/botw/i18n: hint.chest.<key>, hint.shrine.<key>).
def chest_hint(o, links):
    """`links`: who links to what (mapsections.Links). A chest stacked on a lookout tower, frozen (a Freeze link or an
    IceWall), in an enemy camp (TBox_Field_Enemy, opens once the camp is cleared), or created when a dog digs
    (Animal_Dog), a cracked wall (WallCrack) or breakable rocks (Obj_RockBroken) are dealt with; else buried
    (IsInGround), for Magnesis unless it's a NoReaction chest (the DLC's EX treasure, the dogs')."""
    u = o['UnitConfigName']
    into = links.into.get(o['HashId'], ())
    if u.startswith('TBox_Field_Enemy'):
        return 'camp'
    if any(link == 'StackLink' and s['UnitConfigName'].startswith('FldObj_EnemyLookout') for s, link in into):
        return 'lookout'
    if any(link == 'Freeze' or s['UnitConfigName'].startswith('IceWall') for s, link in into):
        return 'ice'
    sources = {s['UnitConfigName'] for s in links.sources(o['HashId'])[0]}
    for prefix, key in (('Animal_Dog', 'dog'), ('WallCrack', 'wall'), ('Obj_RockBroken', 'rocks')):
        if any(n.startswith(prefix) for n in sources):
            return key
    if (o.get('!Parameters') or {}).get('IsInGround') and 'NoReaction' not in u:
        return 'buried'
    return None


# The parts of a shrine's entrance. The SP ones belong to a shrine that appears later; the parts wait for a save flag
# (a LinkTag 'Create's them) when the shrine is hidden or sealed until something is done.
SHRINE_PARTS = (
    'DgnObj_DungeonEntrance',
    'DgnObj_EntranceShutter',
    'DgnObj_EntranceElevator',
    'DgnObj_WarpPoint',
    'DgnObj_EntranceTerminal',
)


class ShrineSeals:
    """`seals(shrine marker)` -> (key, quest name or None) when the shrine is hidden or sealed: 'ice' (an IceWall
    holds it), 'appears' / 'sealed_quest' (after a quest: the one whose steps set the flag the entrance waits for,
    or whose name the flag starts with), 'hidden' / 'sealed' (by something else)."""

    def __init__(self, rf, objs, links, text):
        self.links = links
        self.parts = [o for o in objs if o['UnitConfigName'].startswith(SHRINE_PARTS)]
        pack = gamefiles.byml(rf.pack('Pack/TitleBG.pack', dlc=False)['Quest/QuestProduct.sbquestpack'])
        self.quest_of_flag = {}
        for q in pack:
            for f in [st.get('NextFlag') for st in q.get('Steps', [])] + [
                d.get('DependencyFlag') for d in q.get('StepDependencyFlags') or []
            ]:
                if f:
                    self.quest_of_flag.setdefault(f, q['Name'])
        self.quests = sorted((q['Name'] for q in pack), key=len, reverse=True)  # longest name first
        self.text = text

    def quest_name(self, flag):
        qid = self.quest_of_flag.get(flag) or next((q for q in self.quests if flag.startswith(q + '_')), None)
        return qid and self.text.file(f'QuestMsg/QL_{qid}').get(f'QL_{qid}_Name')

    def __call__(self, m):
        t = m['Translate']
        parts = [o for o in self.parts if abs(o['Translate'][0] - t['X']) < 40 and abs(o['Translate'][2] - t['Z']) < 40]
        into = [(s, link) for o in parts for s, link in self.links.into.get(o['HashId'], ())]
        if any(s['UnitConfigName'].startswith('IceWall') for s, _ in into):
            return 'ice', None
        flags = collections.Counter(
            (s.get('!Parameters') or {}).get('SaveFlag')
            for s, link in into
            if link == 'Create' and s['UnitConfigName'].startswith('LinkTag')
        )
        flags.pop(None, None)
        if not flags:
            return None, None
        quest = self.quest_name(flags.most_common(1)[0][0])
        later = any('SP' in o['UnitConfigName'] for o in parts)
        if quest:
            return ('appears' if later else 'sealed_quest'), quest
        return ('hidden' if later else 'sealed'), None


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
    actors = text.folder('ActorType')
    flags = rf.flags()
    log(f'map data: {len(flags)} save flags')
    static = static_doc(rf)
    rails = {}
    objs = placed_actors(rf, log, rails=rails)
    log(f'map data: {len(objs)} placed actors')
    dlc = dlc_adds(rf, static, objs)
    monuments = text.file(
        'EventFlowMsg/FldObj_RockZoraRelief_A_M_01_ma'
    )  # every monument's text: Talk_ZoraRelief_Mess_NN

    def flag(name):
        return crc(name) if name in flags else None

    def actor_name(a):
        """The game's name for an actor. A variant without a name of its own takes the name of the actor it
        varies: Enemy_Giant_Bone_AllDay (the Stalnox that stays up by day) is Enemy_Giant_Bone, and a single
        Obj_AncientArrow_A_01 from a chest is AncientArrow."""
        tries = [a, a.replace('Put', '', 1)]
        if a.startswith('Obj_'):
            tries.append(a[4:])
        for n in tries:
            if f'{n}_Name' in actors:
                return actors[f'{n}_Name']
        for n in tries:
            while '_' in n:
                n = n.rsplit('_', 1)[0]
                if n not in ('Obj', 'Enemy', 'Npc', 'Item') and f'{n}_Name' in actors:
                    return actors[f'{n}_Name']
        return None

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
    seen = set()
    for m in static.get('LocationMarker', []) + static.get('LocationPointer', []):
        sf, mid, icon = m.get('SaveFlag'), m.get('MessageID'), m.get('Icon')
        if not sf or sf in seen or not mid:
            continue
        # the Champions' Ballad shrines (Dungeon120-135) have no LocationMarker text, only StaticMsg/Dungeon
        name = places.get(mid) or dungeons.get(mid) or mid
        p = pos(m['Translate'])
        if icon == 'Dungeon':
            seen.add(sf)
            o = {
                'internal_name': mid,
                'display_name': name,
                'position': p,
                'completion_hash': flag(f'Clear_{mid}'),
                'found_hash': flag(sf),
            }
            if sf in dlc.markers:
                o['dlc'] = True
            sub = dungeons.get(f'{mid}_sub')
            if sub:
                o['subtitle'] = sub
            seal, quest = seals(m)
            if seal:
                o['seal'] = seal
                if quest:
                    o['seal_quest'] = quest
            data['shrines'].append(o)
        elif icon == 'Tower':
            seen.add(sf)
            n = re.sub(r'\D', '', mid)
            data['towers'].append(
                {
                    'internal_name': mid,
                    'display_name': name,
                    'position': p,
                    'completion_hash': flag(f'MapTower_{int(n):02d}') if n else None,
                }
            )
        elif icon and icon.startswith('Remains'):
            if icon in {o['internal_name'] for o in data['divine_beasts']}:
                continue
            seen.add(sf)
            data['divine_beasts'].append(
                {
                    'internal_name': icon,
                    'display_name': places.get(icon) or name,
                    'position': p,
                    'completion_hash': flag(f'Clear_{icon}'),
                }
            )
        elif (icon in PLACE_ICONS) and sf.startswith('Location_') and sf in flags:
            seen.add(sf)
            # the Ancient Tech Labs (Hateno, Akkala) and the stables are their own categories
            data['tech_labs' if icon == 'Labo' else 'stables' if icon == 'Hatago' else 'locations'].append(
                {
                    'internal_name': mid,
                    'display_name': name,
                    'position': p,
                    'completion_hash': crc(sf),
                    'kind': place_kind(m),
                }
            )
    # a Divine Beast marker moves with the beast; the location marker with Clear_ is the one that counts
    data['shrines'].sort(key=lambda o: o['internal_name'])
    data['towers'].sort(key=lambda o: o['internal_name'])

    data['koroks'] = koroks(static, flags, KorokPuzzles(links, objs, rails))

    # ---- placed actors: Great Fairies, bosses, Lynels, treasure chests
    for o in objs:
        u = o['UnitConfigName']
        hid = o.get('HashId')
        t = o.get('Translate')
        if t is None:
            continue
        zm = ZORA_MONUMENT.fullmatch(u)
        if zm:
            n = int(zm.group(1))
            title = (monuments.get(f'Talk_ZoraRelief_Mess_{n:02d}') or '').split('\n', 1)[0].strip()
            data['zora_monuments'].append(
                {
                    'display_name': title or None,
                    'number': n,
                    'position': pos(t),
                    'actor': u,
                    'completion_hash': flag(f'ZoraRelief_Check_{n:02d}'),
                }
            )
            continue
        if u.startswith('HorseGod'):  # Malanya, who brings back a horse that died; TraversePos: where Link stands
            tp = (o.get('!Parameters') or {}).get('TraversePos')
            data['horse_gods'].append({'display_name': actor_name(u) or u, 'actor': u, 'position': pos(tp or t)})
            continue
        if u.startswith('Npc_DressFairy_'):  # the Great Fairy of fountain N (RevivalGreatFairyN+1 when restored)
            n = int(u.rsplit('_', 1)[1]) + 1
            data['great_fairies'].append(
                {
                    'display_name': actor_name(u) or 'Great Fairy',
                    'position': pos(t),
                    'completion_hash': flag(f'RevivalGreatFairy{n}'),
                    'actor': u,
                }
            )
            continue
        for prefix, key in BOSSES:
            # (the Champions' Ballad's Igneo Talus Titan and Molduking, Enemy_Golem_Fire_R / Enemy_SandwormR, are
            # quest bosses: their IsDefeat flag stays 0 even in a 100% save)
            if u.startswith(prefix) and not u.endswith('R'):
                f = flag(f'MainField_IsDefeat_{u}_{hid}')
                if f is not None:
                    entry = {'display_name': actor_name(u) or u, 'completion_hash': f, 'position': pos(t), 'actor': u}
                    # a Hinox's necklace: the weapons it drops (EquipItem1-5; Default: an empty slot)
                    p = o.get('!Parameters') or {}
                    worn = [p.get(f'EquipItem{i}') for i in range(1, 6)]
                    worn = [n for n in (actor_name(w) for w in worn if w and w != 'Default') if n]
                    if prefix == 'Enemy_Giant' and worn:
                        entry['necklace'] = worn
                    data[key].append(entry)
                break
        if u.startswith('Enemy_Lynel'):
            data['lynels'].append({'display_name': actor_name(u) or 'Lynel', 'position': pos(t), 'actor': u})
        elif u.startswith('TBox_'):
            f = flag(f'MainField_{u}_{hid}')
            if f is None:
                continue
            drop = (o.get('!Parameters') or {}).get('DropActor') or ''
            key = 'armor_chests' if drop.startswith('Armor_') else 'treasure_chests'
            entry = {'completion_hash': f, 'position': pos(t), 'actor': u}
            if hid in dlc.actors:
                entry['dlc'] = True
            hint = chest_hint(o, links)
            if hint:
                entry['hint'] = hint
            if drop:
                entry['display_name'] = actor_name(drop) or drop
                entry['drop'] = drop
            data[key].append(entry)

    data['zora_monuments'].sort(key=lambda o: o['number'])
    data: dict[str, Any] = {
        k: [o for o in v if o.get('completion_hash') is not None or k in ('lynels', 'horse_gods')]
        for k, v in data.items()
    }
    # (a statue is named after the town or spring it stands in: not after a shrine or tower next to it)
    named = [
        (m['Translate'], places[m['MessageID']])
        for m in static.get('LocationMarker', []) + static.get('LocationPointer', [])
        if places.get(m.get('MessageID') or '') and m.get('Icon') not in ('Dungeon', 'Tower')
    ]

    def nearest(t, among):
        return min(among, key=lambda p: (p[0]['X'] - t[0]) ** 2 + (p[0]['Z'] - t[2]) ** 2)[1] if among else None

    placed = ((o['UnitConfigName'], o.get('Translate')) for o in objs)
    data.update(services(placed, SERVICES, lambda t: nearest(t, named)))
    data['dragons'] = dragons(rf, objs, rails, actor_name, lambda t: nearest(t, named))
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
