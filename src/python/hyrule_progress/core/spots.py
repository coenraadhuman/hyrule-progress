"""Spots on a game's map: a place however the game files write it ([x, y, z], or a dict with X/Y/Z or x/y/z), as
map_data.json has it (`pos`) and as the outfit and quest lists do (`point`), and the distance between them."""


def xyz(t):
    """A place's three numbers; a place without a height is on the ground."""
    if isinstance(t, dict):
        upper = 'X' in t
        return t['X' if upper else 'x'], t.get('Y' if upper else 'y', 0), t['Z' if upper else 'z']
    return t[0], t[1], t[2]


def pos(t):
    x, y, z = xyz(t)
    return {'x': round(x, 2), 'y': round(y, 2), 'z': round(z, 2)}


def point(t):
    return [round(v, 1) for v in xyz(t)]


def dist(a, b):
    return sum((a[i] - b[i]) ** 2 for i in range(3)) ** 0.5


def nearest(points, t, within=None):
    """The point closest to `t` (None when there are none, or none `within` that distance)."""
    best = min(points, key=lambda p: dist(p, t), default=None)
    return best if best is not None and (within is None or dist(best, t) <= within) else None
