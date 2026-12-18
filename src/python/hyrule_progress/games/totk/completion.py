"""Which save flag completes which of Tears of the Kingdom's map layers.

Most objects are matched by their completion hash in the save's flag table; Sage's Wills, Addison's signposts and
chests by GUID instead (`savefile.py` reads both).
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from .gamehash import mmh3

STATUS_CLEAR = 1654019904  # 'Clear': shrine done, Korok friends reunited
STATUS_OPEN = 404286466  # 'Open': lightroot activated; shrine found (its door opened)
STATUS_ENTER = 2121473774  # 'Enter': shrine entered, not finished

# category key -> (map_data.json key, how it is completed)
CATEGORIES = {
    'hidden_korok': ('hidden_koroks', 'nonzero'),
    'carry_korok': ('carry_koroks', 'clear'),
    'shrine': ('shrines', 'clear'),
    'lightroot': ('lightroots', 'open'),
    'cave': ('caves', 'nonzero'),
    'bubbul': ('bubbuls', 'nonzero'),
    'well': ('wells', 'nonzero'),
    'chasm': ('chasms', 'nonzero'),
    'location': ('locations', 'nonzero'),
    'skyview_tower': ('skyview_towers', 'nonzero'),
    'great_fairy': ('great_fairies', 'nonzero'),
    'stable': ('stables', 'nonzero'),  # IsVisitLocation.<stable>: visited
    'tech_lab': ('tech_labs', 'nonzero'),  # IsVisitLocation.<lab>: visited
    'horse_god': ('horse_gods', 'none'),  # Malanya: a place to go, nothing to complete
    'hinox': ('hinoxes', 'nonzero'),
    'talus': ('taluses', 'nonzero'),
    'molduga': ('moldugas', 'nonzero'),
    'flux_construct': ('flux_constructs', 'nonzero'),
    'frox': ('froxes', 'nonzero'),
    'gleeok': ('gleeoks', 'nonzero'),
    'lynel': ('lynels', 'none'),  # not tracked: Lynels come back after a Blood Moon
    'sages_will': ('sages_wills', 'guid'),
    'old_map': ('old_maps', 'nonzero'),
    'addison_sign': ('addison_signposts', 'guid'),
    'schema_stone': ('schema_stones', 'nonzero'),
    'yiga_schematic': ('yiga_schematics', 'nonzero'),
    'dragon_tear': ('dragon_tears', 'nonzero'),
    'armor_chest': ('armor_chests', 'guid'),
    'treasure_chest': ('treasure_chests', 'guid'),
    # places to use, nothing to complete
    'goddess_statue': ('goddess_statues', 'none'),
    'cooking_pot': ('cooking_pots', 'none'),
    'dragon': ('dragons', 'none'),  # they fly every day
}

# how a completion hash's value in the table says the object is done (None: not in the save)
STATUS_RULES: dict[str, Callable[[int | None], bool]] = {
    'nonzero': bool,
    'clear': lambda status: status == STATUS_CLEAR,
    'open': lambda status: status == STATUS_OPEN,
    'none': lambda status: False,
}


@dataclass(frozen=True)
class Flags:
    """A save's flag table ({hash: value}) and the GUIDs of what it has opened or used."""

    table: Mapping[int, int]
    guids: set[int]

    def done(self, map_data: Mapping[str, Any]) -> dict[str, list[bool]]:
        """{category: [done or not, per object in map_data order]}."""
        return {cat: self._layer(cat, rule, map_data.get(key, [])) for cat, (key, rule) in CATEGORIES.items()}

    def found(self, map_data: Mapping[str, Any]) -> dict[str, list[bool]]:
        """Shrines found (their door opened, or entered) but not finished yet."""
        shrines = map_data.get('shrines', [])
        return {'shrine': [self.table.get(o['completion_hash']) in (STATUS_OPEN, STATUS_ENTER) for o in shrines]}

    def _layer(self, cat: str, rule: str, objs: list[dict[str, Any]]) -> list[bool]:
        if rule == 'guid':
            return [self._opened(cat, o) for o in objs]
        status_done = STATUS_RULES[rule]
        return [status_done(self.table.get(o.get('completion_hash'))) for o in objs]

    def _opened(self, cat: str, obj: dict[str, Any]) -> bool:
        if int(obj['guid_hash']) in self.guids:
            return True
        # An armor chest also counts once Link has had what it holds (IsGet.<armor>, kept when sold): some saves miss
        # opened armor chests from the GUID list (issue #9: Yiga and Charged sets)
        drop = obj.get('drop') if cat == 'armor_chest' else None
        return bool(drop and self.table.get(mmh3(f'IsGet.{drop}')))
