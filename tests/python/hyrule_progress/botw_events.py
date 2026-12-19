"""Made-up Breath of the Wild event packs (Event/<name>.sbeventpack: a SARC of EventFlow/*.bfevfl), written with
evfl: each flow calls a sub-flow per item it hands out, with the item in CheckTargetActorName."""

import io
from collections.abc import Mapping

import evfl
from evfl.container import Container, ContainerDataPyTypes
from evfl.entry_point import EntryPoint
from evfl.event import Event, SubFlowEvent
from evfl.timeline import Timeline
from evfl.util import make_index
from game_files import sarc

TARGET = 'CheckTargetActorName'
Params = Mapping[str, ContainerDataPyTypes]


def _sub_flow(i: int, params: Params) -> Event:
    event = Event()
    event.name = f'Event{i}'
    event.data = SubFlowEvent()
    event.data.entry_point_name = 'GetItem'
    event.data.params = Container()
    event.data.params.data |= params
    return event


def flow(name: str, *items: str, other: tuple[Params, ...] = ()) -> bytes:
    """A flow handing out `items`, with sub-flows of `other` parameters too."""
    chart = evfl.flowchart.Flowchart()
    chart.name = name
    params = [{TARGET: item} for item in items] + list(other)
    chart.events = [_sub_flow(i, p) for i, p in enumerate(params)]
    entry = EntryPoint('Talk')
    entry.main_event = make_index(chart.events[0])
    chart.entry_points.append(entry)
    event_flow = evfl.EventFlow()
    event_flow.name, event_flow.flowchart = name, chart
    return _written(event_flow)


def _written(event_flow: evfl.EventFlow) -> bytes:
    out = io.BytesIO()
    event_flow.write(out)
    return out.getvalue()


def timeline(name: str, params: Params) -> bytes:
    """A flow file with a cutscene's timeline and no flowchart."""
    cut = Timeline()
    cut.name, cut.params = name, Container()
    cut.params.data |= params
    event_flow = evfl.EventFlow()
    event_flow.name, event_flow.timeline = name, cut
    return _written(event_flow)


def event_pack(flows: dict[str, bytes]) -> bytes:
    """An event pack of these flows, by name."""
    return sarc({f'EventFlow/{name}.bfevfl': data for name, data in flows.items()} | {'Actor/Other.bxml': b''})
