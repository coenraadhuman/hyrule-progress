"""Made-up files the TotK map data build reads for the dragons: their placement and rails, and the pack that says
what one drops. The texts that name them are with the rest, in totk_map_files."""

from game_files import byml, sarc

# the dragons: a route of their own (Rail_For_Dragon_*), or a rail that isn't one (the last battle's spiral), or none
DRAGONS = {
    'Actors': [
        {'Gyaml': 'Enemy_Dragon_Fire', 'Hash': 140, 'Translate': [0, -350, 0], 'Rails': [{'Dst': 901}]},
        {'Gyaml': 'Enemy_Dragon_Light_002', 'Hash': 141, 'Translate': [0, 2000, 0], 'Rails': [{'Dst': 902}]},
        {'Gyaml': 'Enemy_Dragon_Ice', 'Hash': 142, 'Translate': [0, -300, 0]},
    ],
    'Rails': [
        {
            'Hash': 901,
            'IsClosed': True,
            'Dynamic': {'UniqueName': 'Rail_For_Dragon_Fire'},
            'Points': [{'Translate': [9000, 300, 0]}, {'Translate': [9100, 100, 0]}, {'Translate': [9200, 200, 0]}],
        },
        {
            'Hash': 902,
            'Dynamic': {'UniqueName': 'Spiral_Top'},
            'Points': [{'Translate': [0, 2000, 0]}, {'Translate': [10, 2100, 0]}],
        },
    ],
}
# what a dragon drops when a part is shot: the item actors its ActorHolderParam holds (and others that aren't items)
DRAGON_PARTS = {
    'ActorHoldSettings': {
        'Claw': {'Actor': 'Work/Actor/Item_Enemy_39.engine__actor__ActorParam.gyml'},
        'Hair': {'Actor': 'Work/Actor/Enemy_Dragon_Fire_Hair.engine__actor__ActorParam.gyml'},
        'Horn': {'Actor': 'Work/Actor/Item_Enemy_211.engine__actor__ActorParam.gyml'},
    }
}

DRAGON_FILES = {
    'Banc/MainField/DeepHole/Set_DragonRail_Static.bcett.byml.zs': byml(DRAGONS),
    'Pack/Actor/Enemy_Dragon_Fire.pack.zs': sarc(
        {'Component/ActorHolderParam/Enemy_Dragon_Fire.game__component__ActorHolderParam.bgyml': byml(DRAGON_PARTS)}
    ),
}
