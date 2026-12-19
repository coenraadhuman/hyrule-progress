"""An armor piece's effect in the game's own words (BotW's StaticMsg/SpecialStatus, TotK's StaticMsg/Buff), so it
shows in the player's language."""

import re
from collections.abc import Mapping

NO_EFFECT = 'None'
JOINED = re.compile(r'And(?=[A-Z])')  # BotW names two effects as one: ResistColdAndWarmth
SEPARATOR = ' · '


class EffectNames:
    """`names`: the game's text by effect; `aliases`: an armor's effect kind -> the name the text files it under,
    where the two differ."""

    def __init__(self, names: Mapping[str, str], aliases: Mapping[str, str] | None = None):
        self.names, self.aliases = names, aliases or {}

    def label(self, kind: str | None) -> str:
        """The effect's name ('' for none, or for one the game has no words for)."""
        if not kind or kind == NO_EFFECT:
            return ''
        found = (self.names.get(self.aliases.get(part, part), '') for part in JOINED.split(kind))
        return SEPARATOR.join(name for name in found if name)
