"""Build assets/quests.json from your own Breath of the Wild game files (Savage Wind's extracted folder).

    uv run python -m hyrule_progress.games.botw.build_quests \\
        --extracted <Savage Wind data folder>\\extracted [--lang USen]

Reads Quest/QuestProduct.sbquestpack (in Pack/TitleBG.pack: each quest's steps, the flag that ends each
step and the places they point to) and the adventure log texts (QuestMsg/QL_<quest>.msbt), quest giver and
region names from Pack/Bootup_<lang>.pack.
"""

import re
from collections import Counter

from ...core import jsonfile
from ...core.gametext import tidy
from ...core.quests import start as quest_start
from ...core.quests import start_counts
from ...core.spots import point
from . import cli, gamefiles
from .gamefiles import crc
from .mapsections import placed_actors, static_doc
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
NEAR_PIN = 60  # a goal this close to the step's own pin is that pin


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


def npc_spots(objs):
    """{NPC actor: where it is placed}."""
    where = {}
    for o in (o for o in objs if o['UnitConfigName'].startswith('Npc_') and 'Translate' in o):
        where.setdefault(o['UnitConfigName'], []).append(point(o['Translate']))
    return where


def step_needs(quest):
    """A step's real goal when the game keeps it apart from the step (StepDependencyFlags: a flag that has to be set
    before the step's own NextFlag can be, e.g. Misko's treasure found before reporting back)."""
    needs = {}
    for d in quest.get('StepDependencyFlags') or []:
        if d.get('NextFlag') and d.get('DependencyFlag'):
            needs.setdefault(d['NextFlag'], []).append(d['DependencyFlag'])
    return needs


def _dlc_mark(quest):
    return {'dlc': True} if quest.get('AocVersion') else {}


class Quests:
    """The quests in the adventure log as quests.json entries, named in the game text's language."""

    def __init__(self, rf, text, objs):
        self.text, self.flags, self.pack = text, rf.flags(), quest_list(rf)
        self.places, self.actors = text.file('StaticMsg/LocationMarker'), text.folder('ActorType')
        self.names, self.prerequisites = logged_names(self.pack, text), Prerequisites(self.pack)
        self.find_goal, self.givers = goal_finder(objs, static_doc(rf)), npc_spots(objs)
        self.has_dlc = bool(rf.aoc)

    def entries(self):
        return [self._entry(i, q) | _dlc_mark(q) for i, q in enumerate(self.pack) if self._shown(q)]

    def _shown(self, quest):
        """In the adventure log, and the DLC's (AocVersion) only with the DLC: without it they can't be started."""
        return bool(self.names.get(quest['Name'])) and (self.has_dlc or not quest.get('AocVersion'))

    def _entry(self, sort, quest):
        qid, giver, ready = quest['Name'], quest.get('Orderer') or '', f'{quest["Name"]}_Ready'
        steps, spots = self._steps(quest), self.givers.get(giver, [])
        return {
            'id': qid,
            'name': self.names[qid],
            'category': CATEGORY.get(quest.get('Type'), 'side_quest'),
            'sort': sort,
            'giver': self.actors.get(f'{giver}_Name', '') if giver.startswith('Npc') else '',
            'region': self.places.get(quest.get('Location') or '', ''),
            'ready': crc(ready) if ready in self.flags else None,
            'start': quest_start(spots if len(spots) <= MAX_GIVER_SPOTS else [], steps),
            'requires': self.prerequisites.requirement(quest, self.names),
            'steps': steps,
        }

    def _steps(self, quest):
        qid, needs = quest['Name'], step_needs(quest)
        msg = self.text.file(f'QuestMsg/QL_{qid}')
        return [
            self._step(s, tidy(msg.get(f'QL_{qid}_{s.get("MessageName")}', '')), needs) for s in quest.get('Steps', [])
        ]

    def _step(self, s, text, needs):
        nf = s.get('NextFlag')
        step = {'name': s.get('Name', ''), 'flag': crc(nf) if nf and nf in self.flags else None, 'text': text}
        step['points'] = points(s)
        goal = self._goal(step, needs.get(nf, ()), nf)
        return step | {'goal': goal} if goal else step

    def _goal(self, step, needs, flag):
        """Where the game sets what the step waits for, when it is one place: not the quest's first step (Ready:
        that's where it starts), and not where the step's own pin already is. With no pin at all, where the game
        sets the step's own flag."""
        goal = [p for f in needs for p in self.find_goal(f)]
        if not goal and not step['points']:
            goal = self.find_goal(flag)
        near_pin = goal and any(abs(goal[0][0] - p[0]) + abs(goal[0][2] - p[2]) < NEAR_PIN for p in step['points'])
        return goal if len(goal) == 1 and step['name'] != 'Ready' and not near_pin else None


def build(rf, out=OUT, lang='USen', log=print, objs=None):
    """Write quests.json. `objs`: the placed actors, when already read."""
    text, lang = rf.messages(lang)
    quests = Quests(rf, text, placed_actors(rf, log=lambda m: None) if objs is None else objs).entries()
    quests.sort(key=lambda x: (ORDER.get(x['category'], 9), x['sort']))
    jsonfile.write(out, {'lang': lang, 'quests': quests})
    by = dict(Counter(q['category'] for q in quests))
    log(f'{len(quests)} quests {by}; {start_counts(quests)}')
    return quests


def main():
    cli.run(__doc__, build, OUT)


if __name__ == '__main__':
    main()
