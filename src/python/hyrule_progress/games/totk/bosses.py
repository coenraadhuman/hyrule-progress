"""Tears of the Kingdom's bosses: which map layer each kind is on, and what its popup says. Its name, the title its
health bar shows (`ActorMsg/Nickname`: the place it guards) and, for a Hinox, the weapons on its necklace."""

import re

# the second part of a boss's actor name (Enemy_<kind>_...) -> its layer in map_data.json
BOSSES = {
    'Giant': 'hinoxes',
    'Golem': 'taluses',
    'Sandworm': 'moldugas',
    'Zonau': 'flux_constructs',
    'Mogurudo': 'froxes',
    'Drake': 'gleeoks',
}
NICKNAME = 'Life_BossLifeGaugeSubtitle'  # the health bar's title, a label in ActorMsg/Nickname
NECKLACE = re.compile(r'DAC_ElementActorName_\d+$')  # what hangs on a Hinox's necklace (and drops when it falls)


def details(game, actor, dynamic):
    """{display_name, subtitle (when it has one), necklace (when it wears weapons)} of a boss from its actor name
    and its placement's Dynamic parameters."""
    found = {'display_name': game.creature_name(actor) or actor}
    nickname = game.nicknames.get(dynamic.get(NICKNAME, ''))
    if nickname:
        found['subtitle'] = nickname
    worn = [game.item_name(item) for key, item in sorted(dynamic.items()) if NECKLACE.match(key)]
    if named := [name for name in worn if name]:
        found['necklace'] = named
    return found
