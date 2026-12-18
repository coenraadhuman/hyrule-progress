"""How a Tears of the Kingdom chest is hidden or kept, for its popup: from the kind of chest (one in an enemy camp
opens once the camp is cleared) and the links between placed actors. The game names most links after what they do:
an IceWall's FrozenInIce link into the chest, a Flux Construct's ActorHold, the chest's FellowDogLink to the dog that
leads Link to it."""

from collections import defaultdict
from dataclasses import dataclass

CAMP = 'TBox_Field_Enemy'  # TBox_Field_Enemy, _Assassin (Yiga), _Miasma (gloom), _Zonau


@dataclass(frozen=True)
class Rule:
    """A link `into` the chest or `from` it, whose name starts with `link`, with `actor` at its other end."""

    way: str
    link: str
    actor: str
    hint: str

    def matches(self, ends):
        return any(way == self.way and link.startswith(self.link) and other.startswith(self.actor)
                   for way, link, other in ends)  # fmt: skip


RULES = (
    Rule('into', 'FrozenInIce', 'IceWall', 'ice'),
    Rule('into', 'ActorHold', 'Enemy_Zonau_BlockMaster', 'construct'),
    Rule('into', 'BuriedInSandPile', '', 'sand'),
    Rule('into', 'StuckInSludge', '', 'sludge'),
    Rule('into', 'ModelBind', 'Vine_End', 'vine'),
    Rule('into', 'BuriedInCrackObject', '', 'wall'),
    Rule('from', 'StackInfo', 'FldObj_EnemyLookout', 'lookout'),
    Rule('from', 'FellowDogLink', 'Animal_Dog', 'dog'),
)
# only these are kept while reading (every placed actor goes by)
LINKS = tuple(r.link for r in RULES)
NAMED = tuple(r.actor for r in RULES if r.actor)


class ChestHints:
    """`note` every placed actor and `chest` every chest's map entry while reading; `apply` then adds a `hint` to the
    entries of the chests it knows how to find."""

    def __init__(self):
        self.names = {}  # actor hash -> its actor name, of those a rule names
        self.links = []  # (from, link name, to) of the links a rule names
        self.chests = []  # (hash, actor name, map entry)

    def note(self, actor):
        h, gyaml = actor.get('Hash'), actor.get('Gyaml') or ''
        if gyaml.startswith(NAMED):
            self.names.setdefault(h, gyaml)
        links = ((link.get('Name') or '', link.get('Dst')) for link in actor.get('Links') or [])
        self.links += [(h, name, dst) for name, dst in links if name.startswith(LINKS)]

    def chest(self, h, gyaml, entry):
        self.chests.append((h, gyaml, entry))

    def apply(self):
        ends = self._ends()
        for h, gyaml, entry in self.chests:
            hint = 'camp' if gyaml.startswith(CAMP) else next((r.hint for r in RULES if r.matches(ends[h])), None)
            if hint:
                entry['hint'] = hint

    def _ends(self):
        """{actor hash: [(into or from, link name, the actor's name at the other end)]}."""
        ends = defaultdict(list)
        for src, link, dst in self.links:
            ends[dst].append(('into', link, self.names.get(src, '')))
            ends[src].append(('from', link, self.names.get(dst, '')))
        return ends
