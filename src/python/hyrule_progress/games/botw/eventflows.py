"""Breath of the Wild's event flows (Event/*.sbeventpack: SARCs of EventFlow/*.bfevfl, read with evfl): which
flows hand out which armor. A flow hands a piece out by calling a sub-flow with the piece in CheckTargetActorName,
and is named after its quest or its NPC. The DLC brings no event packs of its own."""

from pathlib import Path, PurePosixPath

import evfl
from evfl.event import SubFlowEvent

from ...core import workers as worker_processes
from . import gamefiles

PACKS = 'Event/*.sbeventpack'
FLOW = '.bfevfl'
TARGET = 'CheckTargetActorName'
ARMOR = 'Armor_'


def armor_gifts(rf, workers=None):
    """{armor actor: [names of the flows that hand it out]}. Decompressing the packs is slow Python: in workers."""
    paths = [str(rf.path(rel, dlc=False)) for rel in rf.glob(PACKS)]
    gifts = {}
    for found in worker_processes.each(pack_gifts, paths, workers):
        for name, actor in found:
            gifts.setdefault(actor, set()).add(name)
    return {actor: sorted(names) for actor, names in sorted(gifts.items())}


def pack_gifts(path):
    """(flow name, armor actor) for each piece the flows of one event pack hand out."""
    files = gamefiles.sarc(Path(path).read_bytes())
    flows = ((PurePosixPath(n).stem, data) for n, data in files.items() if n.endswith(FLOW))
    # only a few hundred of the thousands of flows name anything: skip the rest unparsed
    return [(name, actor) for name, data in flows if TARGET.encode() in data for actor in _armor(data)]


def _armor(data):
    event_flow = evfl.EventFlow()
    event_flow.read(data)
    events = event_flow.flowchart.events if event_flow.flowchart else []  # (a cutscene's timeline has none)
    calls = (e.data.params for e in events if isinstance(e.data, SubFlowEvent) and e.data.params)
    targets = (params.data.get(TARGET) for params in calls)
    return [t for t in targets if isinstance(t, str) and t.startswith(ARMOR)]
