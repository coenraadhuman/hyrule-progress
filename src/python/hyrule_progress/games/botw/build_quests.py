"""Build assets/quests.json from your own Breath of the Wild game files (Savage Wind's extracted folder).

    uv run python -m hyrule_progress.games.botw.build_quests \\
        --extracted <Savage Wind data folder>\\extracted [--lang USen]

Reads Quest/QuestProduct.sbquestpack (in Pack/TitleBG.pack: each quest's steps, the flag that ends each
step and the places they point to) and the adventure log texts (QuestMsg/QL_<quest>.msbt), quest giver and
region names from Pack/Bootup_<lang>.pack.
"""

import argparse
import re
import sys
from pathlib import Path

from ...core import jsonfile
from ...core.gametext import tidy
from ...core.quests import start as quest_start
from ...core.quests import start_counts
from ...core.spots import point
from . import gamefiles
from .build_mapdata import crc, placed_actors, static_doc
from .paths import ASSETS
from .prerequisites import Prerequisites

OUT = ASSETS / 'quests.json'
CATEGORY = {'Main': 'main', 'Sub': 'shrine', 'Mini': 'side_quest'}
ORDER = {'main': 0, 'side_quest': 1, 'shrine': 2}
MAX_GIVER_SPOTS = 3  # a giver placed in more places than this (a crowd of the same NPC) says nothing about where to go


def points(step):
    out = []
    for a in step.get('IndicatorActors') or []:
        loc = a.get('Location')
        if isinstance(loc, dict):
            p = point(loc)
            if p not in out and (p[0], p[2]) != (0, 0):
                out.append(p)
    return out


# Hidden goals: many quests pin only the person to report to, while what a step waits for is a flag the game sets
# somewhere else: a trigger placed on the map sets it when you get there (Misko's treasure, a riddle's answer), or a
# shrine appears (Open_DungeonNNN). Triggers closer than GOAL_MERGE metres are one place (a door and its switch);
# a flag set in more places than MAX_GOAL_POINTS says nothing about where to go.
GOAL_MERGE = 250
MAX_GOAL_POINTS = 8


def goal_finder(objs, static):
    """flag -> the places the game sets it ([] when unknown)."""
    setters = {}
    for o in objs:
        f = (o.get('!Parameters') or {}).get('SaveFlag')
        t = o.get('Translate')
        if f and t is not None and t[1] != 0:  # (logic parked at height 0, outside the world, is no place to go)
            setters.setdefault(f, []).append(point(t))
    shrines = {
        m['MessageID']: point(m['Translate'])
        for m in static.get('LocationMarker', [])
        if m.get('Icon') == 'Dungeon' and m.get('MessageID')
    }

    def find(flag):
        m = re.fullmatch(r'Open_(Dungeon\d+)', flag or '')
        if m and m.group(1) in shrines:
            return [shrines[m.group(1)]]
        out = []
        for p in setters.get(flag, ()):
            if all(abs(p[0] - q[0]) + abs(p[2] - q[2]) > GOAL_MERGE for q in out):
                out.append(p)
        return out if len(out) <= MAX_GOAL_POINTS else []

    return find


def quest_list(rf):
    """Every quest, with its steps (Quest/QuestProduct.sbquestpack)."""
    return gamefiles.byml(rf.pack('Pack/TitleBG.pack', dlc=False)['Quest/QuestProduct.sbquestpack'])


def logged_names(pack, text):
    """The names of the quests in the adventure log, by quest id."""
    ids = [q['Name'] for q in pack if not q.get('NotPostNote')]
    names = {qid: text.file(f'QuestMsg/QL_{qid}').get(f'QL_{qid}_Name') for qid in ids}
    return {qid: name for qid, name in names.items() if name}


def build(rf, out=OUT, lang='USen', log=print, objs=None):
    text, lang = rf.messages(lang)
    places = text.file('StaticMsg/LocationMarker')
    actors = text.folder('ActorType')
    flags = rf.flags()
    pack = quest_list(rf)
    # quest givers: where the NPC who gives the quest is placed (when there's just one of them)
    if objs is None:
        objs = placed_actors(rf, log=lambda m: None)
    find_goal = goal_finder(objs, static_doc(rf))
    where = {}
    for o in objs:
        u = o['UnitConfigName']
        if u.startswith('Npc_') and 'Translate' in o:
            t = o['Translate']
            where.setdefault(u, []).append(point(t))

    names, prerequisites = logged_names(pack, text), Prerequisites(pack)
    quests = []
    for i, q in enumerate(pack):
        qid = q['Name']
        msg = text.file(f'QuestMsg/QL_{qid}')
        name = names.get(qid)
        if not name:
            continue
        # a step's real goal when the game keeps it apart from the step (StepDependencyFlags: a flag that has to be
        # set before the step's own NextFlag can be, e.g. Misko's treasure found before reporting back)
        needs = {}
        for d in q.get('StepDependencyFlags') or []:
            if d.get('NextFlag') and d.get('DependencyFlag'):
                needs.setdefault(d['NextFlag'], []).append(d['DependencyFlag'])
        steps = []
        for s in q.get('Steps', []):
            nf = s.get('NextFlag')
            step = {
                'name': s.get('Name', ''),
                'flag': crc(nf) if nf and nf in flags else None,
                'text': tidy(msg.get(f'QL_{qid}_{s.get("MessageName")}', '')),
                'points': points(s),
            }
            goal = [p for f in needs.get(nf, ()) for p in find_goal(f)]
            if not goal and not step['points']:  # no pin at all: where the game sets the step's own flag
                goal = find_goal(nf)
            # only a goal that is one place (not the quest's first step, Ready: that's where it starts), and not
            # where the step's own pin already is
            near_pin = goal and any(abs(goal[0][0] - p[0]) + abs(goal[0][2] - p[2]) < 60 for p in step['points'])
            if len(goal) == 1 and step['name'] != 'Ready' and not near_pin:
                step['goal'] = goal
            steps.append(step)
        giver = q.get('Orderer') or ''
        spots = where.get(giver, [])
        at_giver = spots if len(spots) <= MAX_GIVER_SPOTS else []
        ready = f'{qid}_Ready'
        quests.append(
            {
                'id': qid,
                'name': name,
                'category': CATEGORY.get(q.get('Type'), 'side_quest'),
                'sort': i,
                'giver': actors.get(f'{giver}_Name', '') if giver.startswith('Npc') else '',
                'region': places.get(q.get('Location') or '', ''),
                'ready': crc(ready) if ready in flags else None,
                'start': quest_start(at_giver, steps),
                'requires': prerequisites.requirement(q, names),
                'steps': steps,
            }
        )
    quests.sort(key=lambda x: (ORDER.get(x['category'], 9), x['sort']))
    jsonfile.write(out, {'lang': lang, 'quests': quests})
    by = {}
    for x in quests:
        by[x['category']] = by.get(x['category'], 0) + 1
    log(f'{len(quests)} quests {by}; {start_counts(quests)}')
    return quests


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--extracted', required=True)
    ap.add_argument('--out', default=str(OUT))
    ap.add_argument('--lang', default='USen')
    args = ap.parse_args()
    if not (Path(args.extracted) / 'romfs').is_dir():
        sys.exit('Not a Savage Wind extracted folder (no romfs inside).')
    build(gamefiles.Romfs(args.extracted), args.out, args.lang)


if __name__ == '__main__':
    main()
