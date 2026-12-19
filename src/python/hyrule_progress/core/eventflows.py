"""What the games' event flows (.bfevfl, read with evfl) hand out. A flow gives an item by calling a sub-flow with the
item's actor in one of its parameters: Breath of the Wild's armor in CheckTargetActorName, Tears of the Kingdom's
schema stones in ActorName or (the Depths' Steward Constructs) Draft_Actor. A flow is named after its quest or the
character it belongs to."""

from typing import NamedTuple

import evfl
from evfl.event import SubFlowEvent


class HandOut(NamedTuple):
    """Which items to look for: the sub-flow parameters that name them, and how their actor names start."""

    params: tuple[str, ...]
    prefix: str


def handed_out(flows, kind):
    """(flow name, item) for each item of `kind` the flows ((name, bytes) each) hand out."""
    # most flows name no such item: those are skipped unparsed
    wanted = kind.prefix.encode()
    return [(name, item) for name, data in flows if wanted in data for item in _items(data, kind)]


def by_item(pairs):
    """{item: [names of the flows that hand it out]} of handed_out's pairs."""
    flows = {}
    for name, item in pairs:
        flows.setdefault(item, set()).add(name)
    return {item: sorted(names) for item, names in sorted(flows.items())}


def _items(data, kind):
    event_flow = evfl.EventFlow()
    event_flow.read(data)
    events = event_flow.flowchart.events if event_flow.flowchart else []  # (a cutscene's timeline has none)
    calls = (e.data.params for e in events if isinstance(e.data, SubFlowEvent) and e.data.params)
    named = (params.data.get(name) for params in calls for name in kind.params)
    return [item for item in named if isinstance(item, str) and item.startswith(kind.prefix)]
