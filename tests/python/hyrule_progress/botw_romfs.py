"""A made-up Breath of the Wild extracted folder, as Savage Wind keeps it: the romfs as plain files in
extracted/romfs, the DLC in extracted/aoc1. The `.s*` files are left uncompressed (the reader takes them as they
are when they aren't Yaz0). Small, and nothing from the game itself."""

import struct
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from game_files import Typed, byml, msbt, sarc, text

SCALARS = ((bool, 0, '<I'), (int, 2, '<i'), (float, 1, '<f'))  # AAMP parameter types (bool before int, its base)
STRING = 20  # a string reference
LIST_SIZE, OBJECT_SIZE, PARAM_SIZE = 12, 8, 8
ROOT_AT = 0x30


def crc(name: str) -> int:
    return zlib.crc32(name.encode())


@dataclass
class ParamList:
    """An AAMP parameter list: its objects ({name: {parameter: value}}) and the lists below it."""

    objects: dict[str, dict[str, object]]
    lists: list[ParamList] = field(default_factory=list)


def _in_order(root: ParamList) -> list[ParamList]:
    """Every list, each one's children side by side (breadth first), as the offsets need them."""
    order = [root]
    for plist in order:
        order.extend(plist.lists)
    return order


class _Aamp:
    def __init__(self, root: ParamList):
        self.lists = _in_order(root)
        objects = [o for plist in self.lists for o in plist.objects.values()]
        self.objects_at = ROOT_AT + LIST_SIZE * len(self.lists)
        self.params_at = self.objects_at + OBJECT_SIZE * len(objects)
        self.data_at = self.params_at + PARAM_SIZE * sum(len(o) for o in objects)
        self.out = bytearray(b'AAMP'.ljust(self.data_at, b'\0'))  # (the root list's offset at 0x14 stays 0)

    def value(self, v: object) -> tuple[int, bytes]:
        if isinstance(v, Typed):
            return v.kind, struct.pack('<I', int(v.value))
        if isinstance(v, str):
            return STRING, (v.encode() + b'\0').ljust(-(-(len(v) + 1) // 4) * 4, b'\0')
        kind, layout = next((k, f) for t, k, f in SCALARS if isinstance(v, t))
        return kind, struct.pack(layout, v)

    def write(self) -> bytes:
        objects, params, child = 0, 0, 1
        for i, plist in enumerate(self.lists):
            at = ROOT_AT + LIST_SIZE * i
            heads = (crc(str(i)), (ROOT_AT + LIST_SIZE * child - at) // 4, len(plist.lists))
            struct.pack_into(
                '<IHHHH', self.out, at, *heads, (self.objects_at + 8 * objects - at) // 4, len(plist.objects)
            )
            child += len(plist.lists)
            for name, values in plist.objects.items():
                params = self.params(name, values, objects, params)
                objects += 1
        return bytes(self.out)

    def params(self, name: str, values: dict[str, object], index: int, first: int) -> int:
        at = self.objects_at + OBJECT_SIZE * index
        struct.pack_into('<IHH', self.out, at, crc(name), (self.params_at + 8 * first - at) // 4, len(values))
        for j, (key, v) in enumerate(values.items()):
            kind, data = self.value(v)
            p = self.params_at + PARAM_SIZE * (first + j)
            struct.pack_into('<II', self.out, p, crc(key), kind << 24 | (len(self.out) - p) // 4)
            self.out += data
        return first + len(values)


def aamp(root: ParamList) -> bytes:
    """An AAMP v2 parameter file (little endian): .bshop shop lists, AI programs, drop tables."""
    return _Aamp(root).write()


def drop_table(tables: dict[str, list[str]]) -> bytes:
    """An Actor/DropTable/*.bdrop: a header naming the tables, each with its items."""
    header: dict[str, object] = {'TableNum': len(tables), **{f'Table{i:02d}': t for i, t in enumerate(tables, 1)}}
    items: dict[str, dict[str, object]] = {
        t: {'ColumnNum': len(v), **{f'ItemName{i:02d}': n for i, n in enumerate(v, 1)}} for t, v in tables.items()
    }
    return aamp(ParamList({'Header': header, **items}))


def message_pack(files: dict[str, dict[str, str]]) -> bytes:
    """Pack/Bootup_<lang>.pack: the message archive, with one MSBT file per {'StaticMsg/Dungeon': {label: text}}."""
    msbts = {f'{name}.msbt': msbt({k: text(v) for k, v in texts.items()}) for name, texts in files.items()}
    return sarc({'Message/Msg_USen.product.ssarc': sarc(msbts)})


def game_data(bools: list[str], numbers: list[str]) -> bytes:
    """GameData/gamedata.ssarc: the save flag lists, by data type."""
    return sarc(
        {
            '/bool_data_0.bgdata': byml({'bool_data': [{'DataName': n} for n in bools]}),
            '/s32_data_0.bgdata': byml({'s32_data': [{'DataName': n} for n in numbers]}),
        }
    )


def extracted(folder: Path, files: dict[str, bytes]) -> Path:
    """The extracted folder: `files` by path under it ('romfs/Pack/Bootup.pack', 'aoc1/...')."""
    for rel, data in files.items():
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_bytes(data)
    return folder
