"""Build assets/quests.json from your own TotK Recomp game files (romfs.bin + index.json).

    uv run python -m hyrule_progress.games.totk.build_quests [--romfs <TotK Recomp install>\\romfs] [--lang USen]

Reads RSDB/Challenge (quest list, type, steps, destinations) and Mals/<lang> (quest names and the
adventure log text of each step, quest giver and region names). Needs: pip install zstandard
"""

import argparse
import itertools
import os
import sys
from collections import Counter
from pathlib import Path

from ...core import jsonfile
from ...core.gametext import tidy
from . import gamefiles
from .gamefiles import basename
from .gamehash import mmh3
from .paths import ASSETS
from .prerequisites import Prerequisites

OUT = ASSETS / 'quests.json'
DEFAULT_ROMFS = (
    ([Path(os.environ['TOTK_DIR']) / 'romfs'] if os.environ.get('TOTK_DIR') else [])
    + [Path(f'{d}:/Games/TotK/romfs') for d in 'CDEFG']
    + [Path.home() / 'Games' / 'TotK' / 'romfs']
)

CATEGORY = {'Main': 'main', 'ImportantMini': 'side_adventure', 'Sub': 'shrine', None: 'side_quest'}


def points(dest):
    """All X/Y/Z positions inside a step's DestinationPoint list."""
    found = []

    def walk(o):
        if isinstance(o, dict):
            if {'X', 'Y', 'Z'} <= o.keys():
                found.append([round(o['X'], 1), round(o['Y'], 1), round(o['Z'], 1)])
                return
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(dest)
    return _unique(found)


def _unique(items):
    out = []
    for i in items:
        if i not in out:
            out.append(i)
    return out


def steps(row, info):
    """A quest's steps with their adventure log text and destinations; 'Complete' too when only the text has it."""
    out = [_step(s['Name'], info.get(s['Name'], ''), points(s.get('DestinationPoint'))) for s in row['Steps']]
    if not any(s['name'] == 'Complete' for s in out) and 'Complete' in info:
        out.append(_step('Complete', info['Complete'], []))
    return out


def _step(name, text, where):
    return {'name': name, 'hash': mmh3(name), 'text': tidy(text), 'points': where}


def start(row, quest_steps):
    """Where to start: the giver's own position if a step points at them, else the first located step."""
    giver = row.get('RequestActor')
    at_giver = _unique(
        p
        for s in row['Steps']
        for dest in s.get('DestinationPoint') or []
        if isinstance(dest, dict) and dest.get('Actor') == giver
        for p in points(dest)
    )
    if at_giver:
        return {'points': at_giver[:4], 'exact': True}
    return {'points': next((s['points'] for s in quest_steps if s['points']), [])[:4], 'exact': False}


class Quests:
    """The quest table's rows as quests.json entries, named in the game text's language."""

    def __init__(self, text, prerequisites):
        self.text, self.prerequisites = text, prerequisites
        self.givers = text.file('ActorMsg/Npc')
        self.regions = text.merged('LocationMsg/Location', 'LocationMsg/Dungeon')

    def entry(self, row):
        """The quest, or None for hidden mini-game bookkeeping that isn't in the adventure log."""
        qid = basename(row['__RowId'])
        info = self.text.file(f'ChallengeMsg/Info_{qid}')
        if row.get('IsListAdventureLog') is False or 'Name' not in info:
            return None
        giver, region = basename(row.get('RequestActor')), basename(row.get('RequestLocation'))
        quest_steps = steps(row, info)
        dep = row.get('DependFlagName')
        return {
            'id': qid,
            'name': info['Name'],
            'category': CATEGORY.get(row.get('Category'), 'side_quest'),
            'sort': row.get('SortIndex', 99999),
            'giver': self.givers.get(f'{giver}_Name', ''),
            'region': self.regions.get(region, region),
            'flag': mmh3(f'Step_{qid}'),
            'giver_actor': giver,
            'start': start(row, quest_steps),
            'requires': self.prerequisites.requirement(dep) if dep else None,
            'steps': quest_steps,
        }


def link_series(quests):
    """Quest series: a character (not a letter, statue or voice) gives quests that sit next to each other in the
    adventure log one at a time, e.g. Hoz: Bring Peace to Hyrule Field! -> ... to Necluda! The game decides this in
    dialogue scripts; log order is the inferred stand-in."""
    by_actor = {}
    for q in quests:
        if q['giver_actor'].lower().startswith(('npc_', 'subchallnpc')):
            by_actor.setdefault(q['giver_actor'], []).append(q)
    for group in by_actor.values():
        _link(sorted(group, key=lambda q: q['sort']))


def _link(group):
    for prev, q in itertools.pairwise(group):
        if q['sort'] - prev['sort'] == 1:
            q['after'] = prev['id']


def report(quests, logic):
    """How many quests have a start, a prerequisite and a place in a series."""
    starts = Counter(
        'exact' if q['start']['exact'] else 'approximate' if q['start']['points'] else 'none' for q in quests
    )
    return (
        f'starts: {starts["exact"]} exact, {starts["approximate"]} approximate, {starts["none"]} none; '
        f'prerequisites: {sum(1 for q in quests if q["requires"])} ({len(logic["exprs"])} expressions); '
        f'in a series: {sum(1 for q in quests if q.get("after"))}'
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--romfs')
    ap.add_argument('--lang', default='USen')
    args = ap.parse_args()

    romfs = Path(args.romfs) if args.romfs else next((p for p in DEFAULT_ROMFS if (p / 'index.json').exists()), None)
    if not romfs or not (romfs / 'index.json').exists():
        sys.exit('TotK Recomp romfs folder not found. Pass --romfs <install folder>\\romfs.')
    print(build(gamefiles.Romfs(romfs), OUT, args.lang))


def quest_table(rf):
    """The quest table's rows (the newest RSDB/Challenge.Product.<n>), and where it was read from."""
    path = rf.newest('RSDB/Challenge.Product.', '.rstbl.byml.zs')
    return gamefiles.byml(rf.read(path)), path


def build(rf, out=OUT, lang='USen', log=print):
    """Read the quest table, messages and game data from the game files `rf` and write `out`. Returns a summary
    line."""
    rows, table_path = quest_table(rf)
    text = rf.messages(lang)
    log(f'Reading {table_path} and {text.path}')
    gd_path = rf.newest('GameData/GameDataList.Product.', '.byml.zs')
    log(f'Reading {gd_path}')
    prerequisites = Prerequisites(gamefiles.byml(rf.read(gd_path))['Data'], [basename(r['__RowId']) for r in rows])
    quests = [q for q in map(Quests(text, prerequisites).entry, rows) if q]
    quests.sort(key=lambda q: (q['category'], q['sort'], q['name']))
    link_series(quests)
    source = {'table': table_path, 'messages': text.path, 'gamedata': gd_path}
    jsonfile.write(out, {'source': source, 'quests': quests, 'logic': prerequisites.logic})
    log(report(quests, prerequisites.logic))
    return f'{len(quests)} quests -> {out}  {dict(Counter(q["category"] for q in quests))}'


if __name__ == '__main__':
    main()
