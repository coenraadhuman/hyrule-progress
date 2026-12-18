"""What a Breath of the Wild quest waits for before its giver offers it: the quest's QuestDependencyFlag, a save flag
that is often the one a step of another quest sets (Cooking2 waits for Cooking1's last step)."""


class Prerequisites:
    """Each quest's prerequisite in the QuestProduct quest list, with the quests whose steps set its flag."""

    def __init__(self, pack):
        self.setters = {}
        for quest in pack:
            for step in quest.get('Steps') or []:
                if step.get('NextFlag'):
                    self.setters.setdefault(step['NextFlag'], []).append(quest['Name'])

    def requirement(self, quest, logged):
        """None when the quest waits for nothing; `logged` holds the quests in the adventure log."""
        flag = quest.get('QuestDependencyFlag')
        if not flag:
            return None
        quests = [q for q in self.setters.get(flag, ()) if q != quest['Name'] and q in logged]
        return {'kind': quest.get('QuestDependencyFlagType') or 'bool', 'name': flag, 'quests': quests}
