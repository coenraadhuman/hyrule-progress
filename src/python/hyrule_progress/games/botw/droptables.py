"""Breath of the Wild's drop tables: an actor pack's Actor/DropTable/*.bdrop names its tables in a header, each with
the items it can drop (what a dragon sheds, what the amiibo rune brings)."""

from . import gamefiles
from .gamefiles import crc

DROP_TABLE = 'Actor/DropTable/'


def pack(rf, actor):
    """The files in an actor's pack ({} when there is none or it can't be read)."""
    try:
        return gamefiles.sarc(rf.read(f'Actor/Pack/{actor}.sbactorpack'))
    except FileNotFoundError, ValueError:
        return {}


def tables(files):
    """{table name: [items]} of the pack's drop table ({} when it has none)."""
    data = next((d for n, d in files.items() if n.startswith(DROP_TABLE)), None)
    if data is None:
        return {}
    drop = gamefiles.aamp(data)
    header = drop.get(crc('Header'), {})
    names = [header.get(crc(f'Table{i:02d}')) for i in range(1, (header.get(crc('TableNum')) or 0) + 1)]
    return {name: _items(drop.get(crc(name), {})) for name in names if isinstance(name, str)}


def _items(table):
    found = (table.get(crc(f'ItemName{i:02d}')) for i in range(1, (table.get(crc('ColumnNum')) or 0) + 1))
    return [item for item in found if isinstance(item, str)]
