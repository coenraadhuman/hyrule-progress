"""What a Tears of the Kingdom quest needs before it can be started, from the game data (GameData/GameDataList):
flag defaults, the order of enum values and the BoolExp programs behind each quest's DependFlagName."""

from .gamehash import mmh3

GET_BOOL, ENUM_IS, ENUM_PAST, EXPRESSION = 0, 1, 12, 10
ENUM_TESTS = (ENUM_IS, ENUM_PAST)


def _operand(ins):
    return ins[1] if len(ins) > 1 else None


class Prerequisites:
    """The game data, and the part of it quests.json carries (`logic`) for the page to run the prerequisites with."""

    def __init__(self, game_data, quest_ids):
        self.bools = {x['Hash']: int(bool(x.get('DefaultValue', 0))) for x in game_data.get('Bool', [])}
        self.enums = {
            x['Hash']: {'order': list(x['Values']), 'default': x.get('DefaultValue')} for x in game_data.get('Enum', [])
        }
        self.exprs = {x['Hash']: [list(i) for i in x['Values']] for x in game_data.get('BoolExp', [])}
        self.step_quest = {mmh3(f'Step_{q}'): q for q in quest_ids}  # each quest's step enum
        self.logic = {'exprs': {}, 'bools': {}, 'enums': {}}

    def requirement(self, flag_name):
        """A quest's DependFlagName: a BoolExp (with the quests whose steps it checks), a flag, or unknown."""
        h = mmh3(flag_name)
        if h in self.exprs:
            self._collect(h)
            return _requirement('exp', h, flag_name, sorted(set(self._quests_read(h, set()))))
        if h in self.bools:
            self.logic['bools'][str(h)] = self.bools[h]
            return _requirement('bool', h, flag_name, [])
        return _requirement('unknown', h, flag_name, [])

    def _collect(self, h):
        """Copy expression h, and the flags, enums and expressions it reads, into `logic`."""
        if str(h) in self.logic['exprs'] or h not in self.exprs:
            return
        program = self.exprs[h]
        self.logic['exprs'][str(h)] = program
        for ins in program:
            self._collect_operand(ins[0], _operand(ins))

    def _collect_operand(self, op, arg):
        if op == GET_BOOL and arg in self.bools:
            self.logic['bools'][str(arg)] = self.bools[arg]
        elif op in ENUM_TESTS and arg in self.enums:
            self.logic['enums'][str(arg)] = self.enums[arg]
        elif op == EXPRESSION:
            self._collect(arg)

    def _quests_read(self, h, seen):
        """The quests whose steps expression h checks, through every expression it runs."""
        if h in seen:
            return
        seen.add(h)
        for ins in self.exprs.get(h, []):
            op, arg = ins[0], _operand(ins)
            if op in ENUM_TESTS and arg in self.step_quest:
                yield self.step_quest[arg]
            elif op == EXPRESSION:
                yield from self._quests_read(arg, seen)


def _requirement(kind, h, name, quests):
    return {'kind': kind, 'hash': h, 'name': name, 'quests': quests}
