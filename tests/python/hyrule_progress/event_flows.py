"""Made-up event flows (.bfevfl), as both games keep them, written with evfl: a flow of sub-flow calls, each with its
parameters, or a cutscene's timeline."""

import io
from collections.abc import Mapping

import evfl
from evfl.container import Container, ContainerDataPyTypes
from evfl.entry_point import EntryPoint
from evfl.event import Event, SubFlowEvent
from evfl.timeline import Timeline
from evfl.util import make_index

Params = Mapping[str, ContainerDataPyTypes]


def _sub_flow(i: int, params: Params) -> Event:
    event = Event()
    event.name = f'Event{i}'
    event.data = SubFlowEvent()
    event.data.entry_point_name = 'GetItem'
    event.data.params = Container()
    event.data.params.data |= params
    return event


def sub_flows(name: str, *params: Params) -> bytes:
    """A flow calling a sub-flow with each of `params`."""
    chart = evfl.flowchart.Flowchart()
    chart.name = name
    chart.events = [_sub_flow(i, p) for i, p in enumerate(params)]
    entry = EntryPoint('Talk')
    entry.main_event = make_index(chart.events[0])
    chart.entry_points.append(entry)
    event_flow = evfl.EventFlow()
    event_flow.name, event_flow.flowchart = name, chart
    return _written(event_flow)


def timeline(name: str, params: Params) -> bytes:
    """A flow file with a cutscene's timeline and no flowchart."""
    cut = Timeline()
    cut.name, cut.params = name, Container()
    cut.params.data |= params
    event_flow = evfl.EventFlow()
    event_flow.name, event_flow.timeline = name, cut
    return _written(event_flow)


def _written(event_flow: evfl.EventFlow) -> bytes:
    out = io.BytesIO()
    event_flow.write(out)
    return out.getvalue()
