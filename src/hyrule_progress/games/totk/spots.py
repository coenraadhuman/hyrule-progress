"""Spots on Tears of the Kingdom's map: positions as map_data.json has them, and the distance between them."""


def pos(t):
    return {'x': round(t[0], 2), 'y': round(t[1], 2), 'z': round(t[2], 2)}


def dist(a, b):
    return sum((a[i] - b[i]) ** 2 for i in range(3)) ** 0.5


def nearest(points, t, within=None):
    """The point closest to `t` (None when there are none, or none `within` that distance)."""
    best = min(points, key=lambda p: dist(p, t), default=None)
    return best if best is not None and (within is None or dist(best, t) <= within) else None
