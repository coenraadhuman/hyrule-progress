"""Made-up files the TotK map data build reads for the schema stones: the event flows that hand them out, the Steward
Construct who gives one and the quest that gives another. The texts that name them are with the rest, in
totk_map_files."""

from event_flows import sub_flows
from game_files import byml
from totk_quest_files import at, row

JOSHA = 'Work/Actor/Npc_Josha.engine__actor__ActorParam.gyml'


def gives(name: str, *stones: str) -> bytes:
    return sub_flows(name, *({'ActorName': s, 'IsSuccess': True} for s in stones))


def activates(golem: str, stone: str) -> bytes:
    """A Depths Steward Construct's flow: the shared sub-flow that wakes it names the stone it gives."""
    return sub_flows(golem, {'GolemActor': golem, 'Draft_Actor': stone, 'GetReward_GameData': 'IsGetReward_X'})


FLOWS = 'Event/EventFlow'
SCHEMA_FILES = {
    f'{FLOWS}/Npc_Steward_Minus01.bfevfl.zs': gives('Npc_Steward_Minus01', 'Obj_AutoBuilderDraft_00'),
    f'{FLOWS}/Npc_Steward_Minus01.101.bfevfl.zs': gives('Npc_Steward_Minus01', 'Obj_AutoBuilderDraft_00'),
    f'{FLOWS}/Npc_Steward_Minus02.bfevfl.zs': activates('Npc_Steward_Minus02', 'Obj_AutoBuilderDraft_03'),
    f'{FLOWS}/Main_Balloon.bfevfl.zs': gives('Main_Balloon', 'Obj_AutoBuilderDraft_01'),
    f'{FLOWS}/Demo_Lost.bfevfl.zs': gives('Demo_Lost', 'Obj_AutoBuilderDraft_02'),  # neither placed nor a quest
    f'{FLOWS}/Npc_Yiga.bfevfl.zs': gives('Npc_Yiga', 'Obj_AutoBuilderDraftAssassin_00'),  # a Yiga schematic
    'Banc/MinusField/E-6_Static.bcett.byml.zs': byml(
        {
            'Actors': [
                {'Gyaml': 'Npc_Steward_Minus01', 'Hash': 150, 'Translate': [9300, -400, 0]},
                {'Gyaml': 'Npc_Steward_Minus02', 'Hash': 151, 'Translate': [9500, -400, 0]},
            ]
        }
    ),
    'RSDB/Challenge.Product.110.rstbl.byml.zs': byml(
        [
            row(
                'Main_Balloon',
                1,
                RequestActor=JOSHA,
                Steps=[{'Name': 'Ask', 'DestinationPoint': [at(9400, 0, 0, JOSHA)]}],
            )
        ]
    ),
}
