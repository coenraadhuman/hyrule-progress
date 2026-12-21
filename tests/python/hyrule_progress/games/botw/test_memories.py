"""Breath of the Wild's Captured Memories: the RememberTag actors a save has recalled, in the album's order, with
their photo copied next to the map data and the place it shows. Made-up actors, text and photos."""

from pathlib import Path

from botw_romfs import crc
from botw_world import actor

from hyrule_progress.games.botw.memories import Memories


class Text:
    def file(self, name: str) -> dict:
        return {
            'LayoutMsg/PauseMenu_00': {'0043': 'Subdued Ceremony'},
            'LayoutMsg/AppAlbum_00': {'0000': 'Lanayru Road'},
        }[name]


class Photos:
    def exists(self, path: str) -> bool:
        return path == 'UI/Album/pict_000.jpg'

    def read(self, path: str, dlc: bool) -> bytes:
        return b'photo'


def memory(demo: str, h: int) -> dict:
    return actor('RememberTag', h, [1.0, 2.0, 3.0]) | {'UniqueName': demo}


def test_recalled_memories_with_their_photo_and_the_last_one(tmp_path: Path):
    objs = [memory('Demo126_0', 1), memory('Demo127_0', 2), memory('Demo128_0', 3), memory('Demo138_0', 4)]
    flags = {'IsPlayed_Demo126_0', 'IsPlayed_Demo127_0', 'IsPlayed_Demo138_0'}

    found = Memories(Photos(), Text(), flags).entries(objs, tmp_path / 'memories')

    assert found[0] == {
        'internal_name': 'Demo126_0',
        'display_name': 'Subdued Ceremony',
        'number': 1,
        'position': {'x': 1.0, 'y': 2.0, 'z': 3.0},
        'completion_hash': crc('IsPlayed_Demo126_0'),
        'photo': 'Demo126_0.jpg',
        'place': 'Lanayru Road',
    }
    assert (found[1]['display_name'], 'photo' in found[1]) == ('Demo127_0', False)  # (no title, no photo)
    assert [(m['number'], m.get('last')) for m in found] == [(1, None), (2, None), (13, True)]
    assert (tmp_path / 'memories' / 'Demo126_0.jpg').read_bytes() == b'photo'
