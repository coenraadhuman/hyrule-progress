"""The quests in a Tears of the Kingdom progress.sav: each quest's status and step, and whether a quest that is
ready can be started, by the game's own BoolExp logic (built into quests.json by build_quests)."""

from pathlib import Path
from typing import ClassVar

from .gamehash import mmh3
from .savefile import read_table

STEP_NOT_READY = mmh3('NotReady')
STEP_READY = mmh3('Ready')
STEP_COMPLETE = mmh3('Complete')


def _both(a, b):
    return False if a is False or b is False else (None if a is None or b is None else True)


def _either(a, b):
    return True if a is True or b is True else (None if a is None or b is None else False)


class QuestLog:
    """The flags of one save, read with the game's logic. Answers are True / False / None (the data can't tell)."""

    def __init__(self, table, logic=None):
        self.table = table
        self.logic = logic or {}
        self._results = {}

    def status(self, quest):
        """[status, current step name, can start]; status is locked / available / active / done.

        Each quest has an enum flag Step_<id> whose value is the murmur3 hash of the current step name."""
        step = self.table.get(quest['flag'])
        if step is None or step == STEP_NOT_READY:
            return ['locked', 'NotReady', False]
        if step == STEP_READY:
            return ['available', 'Ready', self.can_start(quest.get('requires'))]
        if step == STEP_COMPLETE:
            return ['done', 'Complete', None]
        name = next((s['name'] for s in quest['steps'] if s['hash'] == step), f'0x{step:08x}')
        return ['active', name, None]

    def can_start(self, requires):
        """The quest's prerequisite (its DependFlagName): a flag, or a BoolExp."""
        if not requires:
            return True
        if requires['kind'] == 'bool':
            return bool(self.flag(requires['hash']))
        if requires['kind'] == 'exp':
            return self.evaluate(requires['hash'])
        return None

    def evaluate(self, h):
        """Run the game's BoolExp program `h` against the save."""
        key = str(h)
        if key in self._results:
            return self._results[key]
        program = self.logic.get('exprs', {}).get(key)
        if program is None:
            return None
        self._results[key] = None  # guard against cycles
        self._results[key] = _Run(self).result(program)
        return self._results[key]

    def flag(self, h):
        """A bool flag: its value in the save, else its default."""
        value = self.table.get(h)
        if value is not None:
            return value != 0
        default = self.logic.get('bools', {}).get(str(h))
        return None if default is None else bool(default)

    def enum_is(self, enum, value):
        current = self._enum(enum)
        return None if current is None else current == value

    def enum_past(self, enum, value):
        """Whether the enum is past `value`, by the order of its values."""
        current = self._enum(enum)
        order = self._enum_info(enum).get('order', [])
        if current not in order or value not in order:
            return None
        return order.index(current) > order.index(value)

    def _enum(self, enum):
        return self.table.get(enum, self._enum_info(enum).get('default'))

    def _enum_info(self, enum):
        return self.logic.get('enums', {}).get(str(enum)) or {}


class _Run:
    """One run of a BoolExp program: postfix, on a stack.

    Opcodes: 0 GetBool, 10 another BoolExp, 1/12 then 2: enum == / > value (by enum order),
    3 AND, 4 OR, 5 NOT. Anything else (bool arrays, ...) counts as unknown."""

    def __init__(self, log):
        self.log = log
        self.stack = []
        self.compare = None  # an enum test (opcode 1 or 12) waiting for its value (opcode 2)

    def result(self, program):
        for ins in program:
            arg = ins[1] if len(ins) > 1 else None
            self.OPCODES.get(ins[0], _Run.unknown)(self, arg)
        return self.stack[-1] if self.stack else None

    def get_bool(self, h):
        self.stack.append(self.log.flag(h))

    def expression(self, h):
        self.stack.append(self.log.evaluate(h))

    def enum_is(self, enum):
        self.compare = lambda value: self.log.enum_is(enum, value)

    def enum_past(self, enum):
        self.compare = lambda value: self.log.enum_past(enum, value)

    def enum_value(self, value):
        if self.compare is None:
            return self.unknown(value)
        compare, self.compare = self.compare, None
        return self.stack.append(compare(value))

    def both(self, _arg):
        self._combine(_both)

    def either(self, _arg):
        self._combine(_either)

    def negate(self, _arg):
        if not self.stack:
            return self.unknown(None)
        value = self.stack.pop()
        return self.stack.append(None if value is None else not value)

    def unknown(self, _arg):
        self.stack.append(None)

    def _combine(self, rule):
        if len(self.stack) < 2:
            return self.unknown(None)
        b, a = self.stack.pop(), self.stack.pop()
        return self.stack.append(rule(a, b))

    OPCODES: ClassVar = {
        0: get_bool,
        10: expression,
        1: enum_is,
        12: enum_past,
        2: enum_value,
        3: both,
        4: either,
        5: negate,
    }


def parse_quests(path, quests, logic=None):
    """{quest id: [status, current step name, can start]} for the quests of quests.json."""
    table, _ = read_table(Path(path).read_bytes())
    log = QuestLog(table, logic)
    return {q['id']: log.status(q) for q in quests}
