"""How a Breath of the Wild treasure chest is hidden, from the actors placed around it: on a lookout tower, frozen,
in an enemy camp, dug up by a dog, behind a cracked wall or rocks, or buried. Keys, worded by the page
(src/web/core/i18n and src/web/games/botw/i18n: hint.chest.<key>)."""


def chest_hint(o, links):
    """`links`: who links to what (mapsections.Links). A chest stacked on a lookout tower, frozen (a Freeze link or an
    IceWall), in an enemy camp (TBox_Field_Enemy, opens once the camp is cleared), or created when a dog digs
    (Animal_Dog), a cracked wall (WallCrack) or breakable rocks (Obj_RockBroken) are dealt with; else buried
    (IsInGround), for Magnesis unless it's a NoReaction chest (the DLC's EX treasure, the dogs')."""
    u = o['UnitConfigName']
    into = links.into.get(o['HashId'], ())
    if u.startswith('TBox_Field_Enemy'):
        return 'camp'
    if any(link == 'StackLink' and s['UnitConfigName'].startswith('FldObj_EnemyLookout') for s, link in into):
        return 'lookout'
    if any(link == 'Freeze' or s['UnitConfigName'].startswith('IceWall') for s, link in into):
        return 'ice'
    sources = {s['UnitConfigName'] for s in links.sources(o['HashId'])[0]}
    for prefix, key in (('Animal_Dog', 'dog'), ('WallCrack', 'wall'), ('Obj_RockBroken', 'rocks')):
        if any(n.startswith(prefix) for n in sources):
            return key
    if (o.get('!Parameters') or {}).get('IsInGround') and 'NoReaction' not in u:
        return 'buried'
    return None
