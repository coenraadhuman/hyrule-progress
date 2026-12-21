"""What keeps a Breath of the Wild shrine hidden or sealed: an IceWall, or a save flag its entrance waits for, set by
a quest or by something else. Read from the actors placed around its entrance and the quest list."""

import collections

from . import gamefiles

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
