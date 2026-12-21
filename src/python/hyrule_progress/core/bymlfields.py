"""A quick look into a big BYML document: one field of each entry of a list, the rest left unread (core.gamefiles.byml
reads all of it)."""

from .gamefiles import ARRAY, DICT, Byml, yaz0


def field_of_each(data, list_key, field):
    """`field` of each entry of the root's `list_key` list (None for an entry without it); [] without the list."""
    doc = Byml(yaz0(data))
    keys = {k: i for i, k in enumerate(doc.keys)}
    found = _entry(doc, doc.root, keys.get(list_key)) if doc.root and doc.data[doc.root] == DICT else None
    if not found or found[0] != ARRAY:
        return []
    at, n = found[1], doc.count(found[1])
    values = at + 4 + ((n + 3) & ~3)
    entries = ((doc.data[at + 4 + i], doc.u32.unpack_from(doc.data, values + i * 4)[0]) for i in range(n))
    return [_field(doc, kind, raw, keys.get(field)) for kind, raw in entries]


def _field(doc, kind, at, key):
    found = _entry(doc, at, key) if kind == DICT else None
    return doc.value(*found) if found else None


def _entry(doc, at, key):
    """(kind, raw value) of `key` (its index in the key table) in the dict at `at`; None when it hasn't it."""
    for i in range(doc.count(at) if key is not None else 0):
        p = at + 4 + i * 8
        if int.from_bytes(doc.data[p : p + 3], doc.order) == key:
            return doc.data[p + 3], doc.u32.unpack_from(doc.data, p + 4)[0]
    return None
