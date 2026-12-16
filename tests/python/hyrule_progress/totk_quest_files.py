"""Made-up game files the TotK quests build reads: the quest table, the game data behind prerequisites,
and the adventure log text."""

from pathlib import Path
from typing import Any

from game_files import byml
from totk_romfs import game_romfs, messages, u32

from hyrule_progress.games.totk.gamehash import mmh3

HOZ = 'Work/Actor/Npc_Hoz000.engine__actor__ActorParam.gyml'
GET, IS, PAST, AND, OR, NOT, EXP = 0, 1, 12, 3, 4, 5, 10
VALUE = 2


def row(qid: str, sort: int, **fields: Any) -> dict[str, Any]:
    return {'__RowId': f'Work/Challenge/{qid}.game__challenge__Challenge.gyml', 'SortIndex': sort, **fields}


def at(x: float, y: float, z: float, actor: str = 'Work/Actor/Other.gyml') -> dict[str, Any]:
    return {'Actor': actor, 'Translate': {'X': x, 'Y': y, 'Z': z}}


ROWS = [
    row(
        'Main_First',
        1,
        Category='Main',
        RequestActor=HOZ,
        RequestLocation='Work/Location/Lookout.gyml',
        DependFlagName='Unlock_First',
        Steps=[
            {'Name': 'GoThere', 'DestinationPoint': [at(1.04, 2, 3, HOZ), at(1.04, 2, 3, HOZ), at(5, 6, 7)]},
            {'Name': 'TalkAgain', 'DestinationPoint': {'Nested': [at(5, 6, 7)]}},
        ],
    ),
    row(
        'Sub_Second',
        2,
        RequestActor=HOZ,
        DependFlagName='Unlock_Second',
        Steps=[{'Name': 'Find', 'DestinationPoint': [at(10, 0, 10)]}, {'Name': 'Complete'}],
    ),
    row(
        'Shrine_Third',
        7,
        Category='Sub',
        RequestActor='Work/Actor/Obj_Letter.gyml',
        DependFlagName='IsReady',
        Steps=[{'Name': 'Read'}],
    ),
    row('Mini_Fourth', 3, Category='ImportantMini', DependFlagName='NoSuchFlag', Steps=[]),
    row('Hidden', 4, IsListAdventureLog=False, Steps=[]),
    row('Nameless', 5, Steps=[]),
    row('Sub_Later', 9, RequestActor=HOZ, Steps=[]),  # Hoz's, but not next to Sub_Second
]
FIRST_STEP = mmh3('Step_Main_First')
GAME_DATA = {
    'Data': {
        'Bool': [{'Hash': u32('IsReady'), 'DefaultValue': True}, {'Hash': u32('IsUnlocked')}],
        'Enum': [
            {'Hash': u32(FIRST_STEP), 'Values': [u32('Ready'), u32('Complete')], 'DefaultValue': u32('Ready')},
            {'Hash': u32('Weather'), 'Values': [u32('Sun'), u32('Rain')]},
        ],
        'BoolExp': [
            # Unlock_Second: IsUnlocked AND Step_Main_First == Complete AND (Unlock_First)
            {
                'Hash': u32('Unlock_Second'),
                'Values': [
                    [GET, u32('IsUnlocked')],
                    [IS, u32(FIRST_STEP)],
                    [VALUE, u32('Complete')],
                    [AND],
                    [EXP, u32('Unlock_First')],
                    [AND],
                    [EXP, u32('Unlock_First')],
                    [OR],
                ],
            },
            # Unlock_First: Step_Main_First past Ready, NOT a flag the data doesn't have, Weather == Rain
            {
                'Hash': u32('Unlock_First'),
                'Values': [
                    [PAST, u32(FIRST_STEP)],
                    [VALUE, u32('Ready')],
                    [GET, 1],
                    [NOT],
                    [IS, u32('Weather')],
                    [VALUE, u32('Rain')],
                    [AND],
                ],
            },
        ],
    }
}
TEXT = {
    'ActorMsg/Npc': {'Npc_Hoz000_Name': 'Hoz'},
    'LocationMsg/Location': {'Lookout': 'Lookout Landing'},
    'ChallengeMsg/Info_Main_First': {
        'Name': 'The First',
        'GoThere': 'Go there.\r\n\n\n\nNow.',
        'Complete': 'Done!',
    },
    'ChallengeMsg/Info_Sub_Second': {'Name': 'The Second', 'Find': 'Find it.', 'Complete': 'Found.'},
    'ChallengeMsg/Info_Shrine_Third': {'Name': 'The Third'},
    'ChallengeMsg/Info_Mini_Fourth': {'Name': 'The Fourth'},
    'ChallengeMsg/Info_Hidden': {'Name': 'Hidden'},
    'ChallengeMsg/Info_Sub_Later': {'Name': 'Later'},
}


def quest_romfs(folder: Path) -> Path:
    return game_romfs(
        folder,
        {
            'RSDB/Challenge.Product.100.rstbl.byml.zs': byml([]),
            'RSDB/Challenge.Product.110.rstbl.byml.zs': byml(ROWS),  # the newest table is read
            'Mals/USen.Product.110.sarc.zs': messages(TEXT),
            'GameData/GameDataList.Product.110.byml.zs': byml(GAME_DATA),
        },
    )
