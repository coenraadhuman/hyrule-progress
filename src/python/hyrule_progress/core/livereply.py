"""A PC port's control socket, read: Link's position from the answer to `pos`, the answer to `goto` (a teleport)
and where one lands, and which port to ask. Savage Wind's protocol, which TotK Recomp speaks too: one JSON line per
answer, {"ok": true, "data": {...}} or {"ok": false, "error": "..."}."""

import json
import re
from dataclasses import dataclass

LIVE_PORT = 7777  # the ports' own choice
MAX_PORT = 65536
TELEPORT_LIFT_M = 2.0  # Link is put this far above the spot and drops onto the ground (Savage Wind's own lift is 1-3)
WORLD_M = 100000  # a position further out than this is no position (also rejects nan and inf)
HYRULE_M = 10000  # Hyrule is about ±6000 across: a teleport goes no further
MAX_YAW = 720
MAX_ERROR = 200  # characters of the game's error kept
_YAW = re.compile(r'(?:^|\s)yaw=(-?\d+(?:\.\d+)?)(?:\s|$)')


@dataclass(frozen=True)
class Dialect:
    """How one PC port speaks the protocol (games/<id>/game.py): both answer on the same port by default."""

    place: str  # its place lines start with this, telling it from the other game's port
    not_in_world: str  # its error on the title screen and while a save loads
    port_setting: str  # the game's setting that names another port
    teleports: bool  # it has `goto`


@dataclass(frozen=True)
class Control:
    """Which port to ask, and how it speaks."""

    speaks: Dialect
    port: int


def _not_live(reason, **more):
    return {'live': False, 'in_world': False, 'reason': reason, **more}


def _answer(line):
    try:
        d = json.loads(line)
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def _coordinates(data, furthest):
    try:
        at = [float(data[k]) for k in ('x', 'y', 'z')]
    except KeyError, TypeError, ValueError:
        return None
    return at if all(abs(v) < furthest for v in at) else None


def _facing(place):
    """The yaw in the place line (0 looks along +z, 90 along +x): Savage Wind's camera, roughly the way Link goes
    during play, or TotK Recomp's Link; and heading: it in degrees clockwise from map north (-z)."""
    m = _YAW.search(place)
    yaw = float(m.group(1)) if m else None
    return {} if yaw is None or abs(yaw) > MAX_YAW else {'yaw': yaw, 'heading': (180.0 - yaw) % 360}


def pos_result(line, speaks):
    """One answer to `pos` -> /api/live fields. {"ok":true,"data":{"x","y","z","stamina","place":"swr:1 x=.. y=..
        z=.. yaw=.. pitch=.. hour=.."}} gives {'live': True, 'in_world': True, 'x', 'y', 'z'[, 'yaw', 'heading']}; the
        error before a save is loaded gives reason 'not_in_world'; anything else 'unreadable'. TotK Recomp's lines start
    "totk:1"."""
    d = _answer(line)
    if d is not None and not d.get('ok'):
        err = str(d.get('error') or '')[:MAX_ERROR]
        return _not_live('not_in_world' if err == speaks.not_in_world else 'unreadable', error=err)
    data = d and d.get('data')
    place = str(data.get('place') or '') if isinstance(data, dict) else ''
    at = _coordinates(data, WORLD_M) if place.startswith(speaks.place) else None
    if at is None:
        return _not_live('unreadable')
    return {'live': True, 'in_world': True, 'x': at[0], 'y': at[1], 'z': at[2]} | _facing(place)


def control(speaks, settings):
    """The port to ask: the game's setting (speaks.port_setting), or LIVE_PORT."""
    port = settings.get(speaks.port_setting, LIVE_PORT)
    return Control(speaks, port if isinstance(port, int) and 0 < port < MAX_PORT else LIVE_PORT)


def goto_command(x, y, z):
    """The `goto` that moves Link to x y z, lifted by TELEPORT_LIFT_M (a target below the ground makes Link fall, and
    many things sit at ground level or in it); None for a spot that's no place in Hyrule."""
    at = _coordinates({'x': x, 'y': y, 'z': z}, HYRULE_M)
    if at is None:
        return None
    return f'goto {at[0]:.2f} {at[1] + TELEPORT_LIFT_M:.2f} {at[2]:.2f}\n'.encode()


def goto_result(line):
    """The answer to `goto`: {'ok': True}, or {'ok': False, 'error': ...}."""
    try:
        d = json.loads(line)
    except ValueError:
        return {'ok': False, 'error': 'unreadable'}
    if isinstance(d, dict) and d.get('ok'):
        return {'ok': True}
    error = d.get('error') if isinstance(d, dict) else None
    return {'ok': False, 'error': str(error or 'failed')[:MAX_ERROR]}
