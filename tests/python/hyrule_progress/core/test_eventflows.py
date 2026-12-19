"""What the games' event flows hand out: the items named in some parameters of their sub-flow calls. Made-up flows."""

from event_flows import sub_flows, timeline

from hyrule_progress.core.eventflows import HandOut, by_item, handed_out

STONES = HandOut(('ActorName', 'Draft_Actor'), 'Obj_Stone_')


def test_each_flow_with_the_items_it_hands_out():
    flows = [
        ('Npc_A', sub_flows('Npc_A', {'ActorName': 'Obj_Stone_00'}, {'ActorName': 'Obj_Stone_01', 'IsSuccess': True})),
        ('Quest_B', sub_flows('Quest_B', {'ActorName': 'Obj_Stone_00'})),
        ('Npc_G', sub_flows('Npc_G', {'GolemActor': 'Npc_G', 'Draft_Actor': 'Obj_Stone_05'})),
    ]

    found = handed_out(flows, STONES)

    assert found == [
        ('Npc_A', 'Obj_Stone_00'),
        ('Npc_A', 'Obj_Stone_01'),
        ('Quest_B', 'Obj_Stone_00'),
        ('Npc_G', 'Obj_Stone_05'),
    ]
    assert by_item(found) == {
        'Obj_Stone_00': ['Npc_A', 'Quest_B'],
        'Obj_Stone_01': ['Npc_A'],
        'Obj_Stone_05': ['Npc_G'],
    }


def test_other_items_parameters_and_flows_are_left_out():
    flows = [
        ('Npc_C', sub_flows('Npc_C', {'ActorName': 'Obj_Rock'}, {'Other': 'Obj_Stone_02'}, {'ActorName': 3})),
        ('Npc_D', sub_flows('Npc_D', {'Count': 1})),
        ('Demo_E', timeline('Demo_E', {'ActorName': 'Obj_Stone_03'})),
    ]

    assert handed_out(flows, STONES) == []


def test_a_flow_handing_an_item_out_twice_is_named_once():
    assert by_item([('Npc_F', 'Obj_Stone_04'), ('Npc_F', 'Obj_Stone_04')]) == {'Obj_Stone_04': ['Npc_F']}
