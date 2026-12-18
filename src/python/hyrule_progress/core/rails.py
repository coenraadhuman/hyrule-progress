"""Rails: the paths the games lay down for what moves (a dragon's route, the loop a Korok's light flies). Points along
one, straight or along its Bezier curves, and its line on the map."""

from .spots import xyz

STEPS = 8  # points along each curve


def along(points, closed=False, per=STEPS):
    """`points`: [(where, control towards the previous point, control towards the next)], [x, y, z] in the world (a
    control None on a straight rail). Points along the rail: straight from point to point, or `per` along each curve.
    A closed rail ends where it starts. None for fewer than two points."""
    if len(points) < 2:
        return None
    out = []
    for i in range(len(points) if closed else len(points) - 1):
        (start, _, leaving), (end, arriving, _) = points[i], points[(i + 1) % len(points)]
        out += _curve((start, leaving, arriving, end), per) if leaving and arriving else [start]
    out.append(points[0][0] if closed else points[-1][0])
    return out


def _curve(controls, per):
    """`per` points of a cubic Bezier curve from its first control on (not its last)."""
    return [_at(controls, k / per) for k in range(per)]


def _at(controls, t):
    p0, p1, p2, p3 = controls
    u = 1 - t
    return [u * u * u * p0[j] + 3 * u * u * t * p1[j] + 3 * u * t * t * p2[j] + t * t * t * p3[j] for j in range(3)]


def route(points):
    """The line a rail draws on the map: [x, z] of each point (a list, or a position as core.spots keeps them), to the
    metre."""
    return [[round(x), round(z)] for x, _, z in map(xyz, points)]
