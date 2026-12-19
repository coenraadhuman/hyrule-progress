"""Breath of the Wild's event flows: which flows hand out which armor. Made-up event packs."""

from pathlib import Path

from botw_events import TARGET, event_pack, flow, timeline
from botw_romfs import extracted

from hyrule_progress.games.botw import eventflows
from hyrule_progress.games.botw.gamefiles import Romfs


def romfs(folder: Path, packs: dict[str, bytes]) -> Romfs:
    return Romfs(extracted(folder, {f'romfs/Event/{name}.sbeventpack': data for name, data in packs.items()}))


def test_the_armor_each_flow_hands_out(tmp_path: Path):
    rf = romfs(
        tmp_path,
        {
            'Quest_A': event_pack({'Quest_A': flow('Quest_A', 'Armor_001_Head', 'Armor_001_Upper')}),
            'Npc_B': event_pack(
                {'Npc_B': flow('Npc_B', 'Armor_001_Head'), 'Npc_B_Talk': flow('Npc_B_Talk', other=({'Count': 1},))}
            ),
        },
    )

    assert eventflows.armor_gifts(rf, workers=1) == {
        'Armor_001_Head': ['Npc_B', 'Quest_A'],
        'Armor_001_Upper': ['Quest_A'],
    }


def test_other_items_and_parameters_are_left_out(tmp_path: Path):
    others = ({TARGET: 'Item_Fruit_A'}, {TARGET: 5}, {'Count': 1})
    rf = romfs(tmp_path, {'Npc_C': event_pack({'Npc_C': flow('Npc_C', other=others)})})

    assert eventflows.armor_gifts(rf, workers=1) == {}


def test_a_cutscene_without_a_flowchart_hands_nothing_out(tmp_path: Path):
    rf = romfs(tmp_path, {'Demo_E': event_pack({'Demo_E': timeline('Demo_E', {TARGET: 'Armor_004_Head'})})})

    assert eventflows.armor_gifts(rf, workers=1) == {}


def test_a_flow_handing_a_piece_out_twice_is_named_once(tmp_path: Path):
    rf = romfs(tmp_path, {'Npc_D': event_pack({'Npc_D': flow('Npc_D', 'Armor_002_Head', 'Armor_002_Head')})})

    assert eventflows.armor_gifts(rf, workers=1) == {'Armor_002_Head': ['Npc_D']}


def test_the_packs_are_read_in_worker_processes_too(tmp_path: Path):
    packs = {f'Npc_{i}': event_pack({f'Npc_{i}': flow(f'Npc_{i}', 'Armor_003_Head')}) for i in range(3)}

    assert eventflows.armor_gifts(romfs(tmp_path, packs), workers=2) == {'Armor_003_Head': ['Npc_0', 'Npc_1', 'Npc_2']}
