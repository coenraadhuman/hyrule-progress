"""Breath of the Wild's Captured Memories: the 13 spots are RememberTag actors named after the cutscene they play
(Demo126_0 ... Demo138_0; IsPlayed_<name> is set once it's recalled), in the album's order: photo N is
UI/Album/pict_<NNN>.jpg, the place it shows LayoutMsg/AppAlbum_00 label <NNNN> (the 13th has no photo). The titles
are in the memory list of LayoutMsg/PauseMenu_00, where the Champions' memories sit in between: MEMORY_TITLES are
the 13 in album order."""

from ...core.spots import pos
from .gamefiles import crc

MEMORIES = [f'Demo{n}_0' for n in range(126, 139)]
MEMORY_TITLES = ['0043', '0044', '0045', '0047', '0048', '0049', '0051', '0052', '0053', '0054', '0055', '0056', '0057']
LAST = len(MEMORIES) - 1  # the one the twelve lead to


class Memories:
    """The memory spots a save can recall, each with its album photo copied into `photo_dir` (served next to the
    map data)."""

    def __init__(self, rf, text, flags):
        self.rf, self.flags = rf, flags
        self.titles, self.places = text.file('LayoutMsg/PauseMenu_00'), text.file('LayoutMsg/AppAlbum_00')

    def entries(self, objs, photo_dir):
        spots = {o.get('UniqueName'): o for o in objs if o['UnitConfigName'] == 'RememberTag'}
        found = ((i, spots.get(demo)) for i, demo in enumerate(MEMORIES))
        return [
            self._memory(i, o) | self._photo(i, photo_dir)
            for i, o in found
            if o and f'IsPlayed_{MEMORIES[i]}' in self.flags
        ]

    def _memory(self, i, o):
        demo = MEMORIES[i]
        at = (o.get('!Parameters') or {}).get('TraversePos') or o['Translate']  # where the memory comes back
        return {
            'internal_name': demo,
            'display_name': self.titles.get(MEMORY_TITLES[i]) or demo,
            'number': i + 1,
            'position': pos(at),
            'completion_hash': crc(f'IsPlayed_{demo}'),
        }

    def _photo(self, i, photo_dir):
        photo = f'UI/Album/pict_{i:03d}.jpg'
        if i == LAST:
            return {'last': True}
        if not self.rf.exists(photo):
            return {}
        photo_dir.mkdir(parents=True, exist_ok=True)
        (photo_dir / f'{MEMORIES[i]}.jpg').write_bytes(self.rf.read(photo, dlc=False))
        place = self.places.get(f'{i:04d}')
        return {'photo': f'{MEMORIES[i]}.jpg'} | ({'place': place} if place else {})
