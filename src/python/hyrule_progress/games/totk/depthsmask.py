"""What the Depths map is lit by, from the game's graphics settings (MinusFieldMapMaskParam): each Lightroot's
metaball scales (entry i is CheckPoint<i>) and the extra spots lit once all their Lightroots are. The page draws
the mask from them (src/web/core/depthsmask.ts)."""

import re

from ...core.gamefiles import byml, sarc
from ...core.spots import pos

PACK = 'Pack/Bootup.Nin_NX_NVN.pack.zs'
PARAM = 'System/GameGraphics/ModelSceneExtensionParam/Default.game__gfx__ModelSceneExtensionParam.bgyml'
NUMBER = re.compile(r'^CheckPoint(\d+)$')
DEFAULT_SCALE = 1.0  # what the game takes for a scale its settings leave out


def settings(rf):
    if PACK not in rf.files:
        return {}
    pack = sarc(rf.read(PACK))
    return (byml(pack[PARAM]) or {}).get('MinusFieldMapMaskParam') or {} if PARAM in pack else {}


def scales(entries, name):
    number = NUMBER.match(name)
    i = int(number[1]) if number else len(entries)
    entry = entries[i] if i < len(entries) else {}
    return [entry.get('PlusMetaballScale', DEFAULT_SCALE), entry.get('MinusMetaballScale', DEFAULT_SCALE)]


def lit_spot(spot):
    links = [f'CheckPoint{i:03d}' for i in spot.get('LinkArrivalPointIndexList') or []]
    return {'position': pos(spot['Position']), 'radius': spot['Radius'], 'lightroots': links}


def add(data, rf):
    """Give each Lightroot in `data` its scales (`metaball`: [lit, unlit]) and add the extra spots (`lit_spots`)."""
    found = settings(rf)
    entries = found.get('ArrivalPointMaskParam') or []
    for o in data['lightroots']:
        o['metaball'] = scales(entries, o['internal_name'])
    data['lit_spots'] = [lit_spot(s) for s in found.get('ExtendArrivalPointList') or []]
