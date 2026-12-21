"""The made-up quest list (Quest/QuestProduct.sbquestpack) of the Breath of the Wild game files, with its
adventure log text, save flags and the actors on the map that set a step's flag."""

from botw_world import actor


def pin(x: float, z: float, y: float = 0.0) -> dict:
    return {'Location': {'X': x, 'Y': y, 'Z': z}}


def step(name: str, flag: str | None = None, *pins: dict, message: str | None = None) -> dict:
    s: dict = {'Name': name, 'MessageName': message or name}
    if flag:
        s['NextFlag'] = flag
    if pins:
        s['IndicatorActors'] = list(pins)
    return s


def needs(flag: str) -> dict:
    """A quest's prerequisite: the flag that has to be set before its giver offers it."""
    return {'QuestDependencyFlag': flag, 'QuestDependencyFlagType': 'bool'}


MAIN_STEPS = [
    step('Ready', 'Qst_Main_Ready', pin(100, 100, 5), pin(100, 100, 5), pin(0, 0), {'Location': 'nowhere'}),
    step('Find', 'Qst_Main_Find'),
    step('Report', 'Qst_Main_Report', pin(600, 600)),
    step('Back', 'Qst_Main_Back', pin(800, 800)),
    step('Wait'),
]
SHRINE_STEPS = [step('Open', 'Open_Dungeon000'), step('Far', 'Open_Dungeon999')]
SIDE_STEPS = [step('Ready', 'Qst_Many_Ready', pin(50, 50)), step('Go', 'Flag_Close'), step('Lost', 'Qst_Many_Lost')]
SIGN_STEPS = [step('Ready', 'Qst_Main_Find'), step('Go', 'Flag_Flat')]
MANY_NEEDS = ('Flag_Many', 'Flag_Close')  # (one set in too many places, one in one place)
QUESTS = [
    {
        'Name': 'Qst_Seal', 'Steps': [{'Name': 'Ready'}, {'Name': 'Open', 'NextFlag': 'Flag_SealOpen'}],
        **needs('Flag_SealOpen'),
    },
    {'Name': 'Qst_Later', 'StepDependencyFlags': [{'DependencyFlag': 'Qst_Later_Step'}, {}], **needs('Qst_NoLog_Done')},
    {'Name': 'Qst'},
    {
        'Name': 'Qst_Main', 'Type': 'Main', 'Orderer': 'Npc_Impa', 'Location': 'Kakariko', 'Steps': MAIN_STEPS,
        'StepDependencyFlags': [
            {'NextFlag': 'Qst_Main_Report', 'DependencyFlag': 'Qst_Main_Treasure'},
            {'NextFlag': 'Qst_Main_Back', 'DependencyFlag': 'Qst_Main_Switch'},
            {'NextFlag': 'Qst_Main_Wait'},
        ],
    },
    {'Name': 'Qst_NoLog', 'NotPostNote': True, 'Steps': [step('Done', 'Qst_NoLog_Done')]},
    {'Name': 'Qst_Shrine', 'Type': 'Sub', 'Orderer': 'Npc_Gone', 'Steps': SHRINE_STEPS},
    {
        'Name': 'Qst_Many', 'Type': 'Mini', 'Orderer': 'Npc_Crowd', 'Steps': SIDE_STEPS,
        'StepDependencyFlags': [{'NextFlag': 'Qst_Many_Lost', 'DependencyFlag': f} for f in MANY_NEEDS],
        **needs('Qst_Main_Find'),
    },
    {
        'Name': 'Qst_Sign', 'Type': 'Odd', 'Orderer': 'Sign_Board', 'Steps': SIGN_STEPS, 'AocVersion': 1,
        **needs('Flag_Dlc'),
    },
]  # fmt: skip
QUEST_TEXTS = {
    'QuestMsg/QL_Qst_Seal': {'QL_Qst_Seal_Name': 'The Seal'},
    'QuestMsg/QL_Qst_Later': {'QL_Qst_Later_Name': 'Later On'},
    'QuestMsg/QL_Qst_Main': {'QL_Qst_Main_Name': 'Main Quest', 'QL_Qst_Main_Ready': 'Go\r\n\n\n\nnow ',
                             'QL_Qst_Main_Find': 'Find it'},
    'QuestMsg/QL_Qst_NoLog': {'QL_Qst_NoLog_Name': 'Not in the log'},
    'QuestMsg/QL_Qst_Shrine': {'QL_Qst_Shrine_Name': 'Shrine Quest'},
    'QuestMsg/QL_Qst_Many': {'QL_Qst_Many_Name': 'Side Quest'},
    'QuestMsg/QL_Qst_Sign': {'QL_Qst_Sign_Name': 'Sign Quest'},
    'ActorType/Npc': {'Npc_Impa_Name': 'Impa', 'Npc_Crowd_Name': 'Crowd'},
}  # fmt: skip
QUEST_FLAGS = ['Qst_Main_Ready', 'Qst_Main_Find', 'Qst_Main_Report', 'Qst_Shrine_Ready', 'Flag_Many', 'Qst_Many_Ready']
SETTERS = [
    actor('Npc_Impa', 80, [100.0, 5.0, 100.0]),
    actor('Npc_Crowd', 81, [20.0, 1.0, 0.0]),
    actor('Npc_Crowd', 82, [30.0, 1.0, 0.0]),
    actor('Npc_Crowd', 83, [40.0, 1.0, 0.0]),
    actor('Npc_Crowd', 84, [50.0, 1.0, 0.0]),
    actor('EventTag', 85, [500.0, 10.0, 500.0], SaveFlag='Qst_Main_Find'),
    actor('EventTag', 86, [700.0, 10.0, 700.0], SaveFlag='Qst_Main_Treasure'),
    actor('EventTag', 87, [810.0, 10.0, 800.0], SaveFlag='Qst_Main_Switch'),
    actor('EventTag', 88, [900.0, 0.0, 900.0], SaveFlag='Flag_Flat'),
    actor('EventTag', 89, [1100.0, 10.0, 1100.0], SaveFlag='Flag_Close'),
    actor('EventTag', 90, [1200.0, 10.0, 1100.0], SaveFlag='Flag_Close'),
    *(actor('EventTag', 92 + i, [2000.0 + 300 * i, 10.0, 0.0], SaveFlag='Flag_Many') for i in range(9)),
]
