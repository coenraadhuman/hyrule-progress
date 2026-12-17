"""What Tears of the Kingdom's map data is named and checked by: the game text in one language, the bool flags of
GameData/GameDataList (an object is only tracked when the game has its flag), and which armor each old map leads to
(RSDB/PouchActorInfo TreasureMapContent)."""

from . import gamefiles
from .gamefiles import basename


class GameData:
    def __init__(self, rf, lang):
        text = rf.messages(lang)
        self.places = text.merged('LocationMsg/Location', 'LocationMsg/Dungeon')
        self.drafts = text.file('ActorMsg/AutoBuilderDraft')
        self.items = text.file('ActorMsg/PouchContent')
        self.npcs = text.file('ActorMsg/Npc')
        self.creatures = text.file('ActorMsg/PictureBook')
        self.nicknames = text.file('ActorMsg/Nickname')
        game_data = gamefiles.byml(rf.read(rf.newest('GameData/GameDataList.Product.', '.byml.zs')))['Data']
        self.flags = {x['Hash'] for x in game_data.get('Bool') or []}
        pouch = gamefiles.byml(rf.read(rf.newest('RSDB/PouchActorInfo.', '.byml.zs')))
        self.treasure_maps = {
            r['__RowId']: basename(r['TreasureMapContent']) for r in pouch if r.get('TreasureMapContent')
        }

    def place(self, name):
        return self.places.get(name, name)

    def item_name(self, actor):
        """In-game name of a chest's content: 'Royal Guard Cap', 'Diamond', 'Arrow x 5', ... ('' when it has none)."""
        return _name(self.items, actor)

    def creature_name(self, actor):
        """The Compendium's name of a creature: 'Hinox', 'Stone Talus', ... ('' when it has none)."""
        return _name(self.creatures, actor)


def _name(text, actor):
    """An actor's <actor>_Name label, or that of the actor it is a variant of (Enemy_Giant_Junior_KeyCrystal: a
    Enemy_Giant_Junior); '' when there is none."""
    parts = actor.split('_')
    while parts:
        name = text.get('_'.join(parts) + '_Name')
        if name:
            return name
        parts.pop()
    return ''
