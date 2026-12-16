"""A made-up Tears of the Kingdom romfs, as TotK Recomp keeps it: the files zstd-compressed in romfs.bin, with the
game's zstd dictionaries in Pack/ZsDic.pack.zs. Small, and nothing from the game itself."""

from pathlib import Path

from game_files import Typed, msbt, romfs, sarc, text, zs

from hyrule_progress.games.totk.gamehash import mmh3

PACK_DICT = b'pack dictionary: actor component params ' * 4
ZS_DICT = b'zs dictionary: messages and tables ' * 4


def game_romfs(folder: Path, files: dict[str, bytes]) -> Path:
    """The romfs folder with `files` (compressed when their name ends in .zs) and the zstd dictionaries."""
    dictionaries = sarc({'pack.zsdic': PACK_DICT, 'zs.zsdic': ZS_DICT})
    packed = {path: zs(data) if path.endswith('.zs') else data for path, data in files.items()}
    return romfs(folder, {'Pack/ZsDic.pack.zs': zs(dictionaries), **packed})


def messages(files: dict[str, dict[str, str]]) -> bytes:
    """A Mals/<lang> archive: {'ActorMsg/Npc': {label: text}} as one MSBT file each."""
    return sarc({f'{name}.msbt': msbt({k: text(v) for k, v in texts.items()}) for name, texts in files.items()})


def u32(name: str | int) -> Typed:
    """A hash as the game stores it (BYML u32): of a name, or a number as it is."""
    return Typed(0xD3, mmh3(name) if isinstance(name, str) else name)
