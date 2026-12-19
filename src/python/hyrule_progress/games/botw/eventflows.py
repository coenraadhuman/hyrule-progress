"""Breath of the Wild's event flows (Event/*.sbeventpack: SARCs of EventFlow/*.bfevfl): which flows hand out which
armor (core.eventflows). The DLC brings no event packs of its own."""

from pathlib import Path, PurePosixPath

from ...core import workers as worker_processes
from ...core.eventflows import HandOut, by_item, handed_out
from . import gamefiles

PACKS = 'Event/*.sbeventpack'
FLOW = '.bfevfl'
ARMOR = HandOut(('CheckTargetActorName',), 'Armor_')


def armor_gifts(rf, workers=None):
    """{armor actor: [names of the flows that hand it out]}. Decompressing the packs is slow Python: in workers."""
    paths = [str(rf.path(rel, dlc=False)) for rel in rf.glob(PACKS)]
    return by_item(pair for found in worker_processes.each(pack_gifts, paths, workers) for pair in found)


def pack_gifts(path):
    """(flow name, armor actor) for each piece the flows of one event pack hand out."""
    files = gamefiles.sarc(Path(path).read_bytes())
    return handed_out(((PurePosixPath(n).stem, d) for n, d in files.items() if n.endswith(FLOW)), ARMOR)
