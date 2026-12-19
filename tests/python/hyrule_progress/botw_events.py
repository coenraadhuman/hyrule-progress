"""Made-up Breath of the Wild event packs (Event/<name>.sbeventpack: a SARC of EventFlow/*.bfevfl): each flow calls a
sub-flow per item it hands out, with the item in CheckTargetActorName."""

from event_flows import Params, sub_flows
from game_files import sarc

TARGET = 'CheckTargetActorName'


def flow(name: str, *items: str, other: tuple[Params, ...] = ()) -> bytes:
    """A flow handing out `items`, with sub-flows of `other` parameters too."""
    return sub_flows(name, *({TARGET: item} for item in items), *other)


def event_pack(flows: dict[str, bytes]) -> bytes:
    """An event pack of these flows, by name."""
    return sarc({f'EventFlow/{name}.bfevfl': data for name, data in flows.items()} | {'Actor/Other.bxml': b''})
