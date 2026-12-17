"""Building map_data.json from Breath of the Wild's game files: what the actors placed on the map give, bosses,
chests, Great Fairies, monuments, services, dragons and memories. Made-up files, laid out as the game's are."""

from botw_map_build import MapBuild, at
from botw_romfs import crc


def test_bosses_once_each_with_a_hinox_necklace(map_build: MapBuild):
    data = map_build.data

    hinoxes = [(o['display_name'], o['actor'], o['completion_hash'], o.get('necklace')) for o in data['hinoxes']]
    assert hinoxes == [
        ('Hinox', 'Enemy_Giant_Junior', crc('MainField_IsDefeat_Enemy_Giant_Junior_10'), ["Traveler's Sword"]),
        ('Stalnox', 'Enemy_Giant_Bone_AllDay', crc('MainField_IsDefeat_Enemy_Giant_Bone_AllDay_11'), None),
    ]
    assert data['taluses'] == [
        {
            'display_name': 'Stone Talus',
            'completion_hash': crc('MainField_IsDefeat_Enemy_Golem_Junior_17'),
            'position': at(9600, 20),
            'actor': 'Enemy_Golem_Junior',
        }
    ]  # (not the quest's boss; no necklace)
    assert data['moldugas'] == []  # (no flag)
    assert [(o['display_name'], o['actor']) for o in data['lynels']] == [
        ('Lynel', 'Enemy_Lynel_Senior'),
        ('Lynel', 'Enemy_Lynel_Dark'),
    ]


def test_chests_by_what_they_hold(map_build: MapBuild):
    data = map_build.data

    assert data['armor_chests'] == [
        {
            'completion_hash': crc('MainField_TBox_Field_Iron_31'),
            'position': at(10100),
            'actor': 'TBox_Field_Iron',
            'display_name': 'Hylian Tunic',
            'drop': 'Armor_001_Upper',
        }
    ]
    chests = [(o['actor'], o.get('display_name'), o.get('hint')) for o in data['treasure_chests']]
    assert chests == [
        ('TBox_Field_Enemy_Normal', 'Apple', 'camp'),
        ('TBox_Field_Wood', 'Item_Unnamed', None),
        ('TBox_Field_Stone', None, None),
        ('TBox_Field_Wood', 'Ancient Arrow', None),
    ]


def test_fairies_monuments_malanya_and_services(map_build: MapBuild):
    data = map_build.data

    assert data['great_fairies'] == [
        {
            'display_name': 'Great Fairy Cotera',
            'position': at(6500),
            'completion_hash': crc('RevivalGreatFairy1'),
            'actor': 'Npc_DressFairy_00',
        }
    ]
    monuments = [(o['number'], o['display_name'], o['completion_hash']) for o in data['zora_monuments']]
    assert monuments == [(1, 'The First Monument', crc('ZoraRelief_Check_01')), (2, None, crc('ZoraRelief_Check_02'))]
    assert [(o['display_name'], o['position']) for o in data['horse_gods']] == [
        ('Malanya', at(6310, 1)),
        ('Malanya', at(6400)),
    ]
    assert data['goddess_statues'] == [{'position': at(3000, z=3000), 'subtitle': 'Kakariko Village'}]
    assert data['cooking_pots'] == [{'position': at(3200, z=3000)}, {'position': at(3500, z=3000)}]


def test_a_dragon_rises_from_the_ground_and_drops_its_parts(map_build: MapBuild):
    data = map_build.data

    assert data['dragons'] == [
        {
            'display_name': 'Farosh',
            'actor': 'Enemy_Dragon_Farosh',
            'kind': 'Farosh',
            'position': at(5000, 150, 5000),
            'place': 'Lookout Point',
            'drops': ["Farosh's Horn"],
            'route': [[[5100, 5000], [5200, 5100]], [[5000, 5000], [5100, 5000]]],
        }
    ]


def test_memories_with_their_album_photo(map_build: MapBuild):
    data = map_build.data

    assert data['memories'] == [
        {
            'internal_name': 'Demo126_0',
            'display_name': 'Lanayru Road',
            'number': 1,
            'position': at(7001, 2),
            'completion_hash': crc('IsPlayed_Demo126_0'),
            'photo': 'Demo126_0.jpg',
            'place': 'West Gate',
        },
        {
            'internal_name': 'Demo128_0',
            'display_name': 'Demo128_0',
            'number': 3,
            'position': at(7200),
            'completion_hash': crc('IsPlayed_Demo128_0'),
            'photo': 'Demo128_0.jpg',
        },
        {
            'internal_name': 'Demo130_0',
            'display_name': 'Demo130_0',
            'number': 5,
            'position': at(7400),
            'completion_hash': crc('IsPlayed_Demo130_0'),
        },
        {
            'internal_name': 'Demo138_0',
            'display_name': 'Hyrule Castle',
            'number': 13,
            'position': at(7300),
            'completion_hash': crc('IsPlayed_Demo138_0'),
            'last': True,
        },
    ]
    assert sorted(p.name for p in (map_build.assets / 'memories').iterdir()) == ['Demo126_0.jpg', 'Demo128_0.jpg']
    assert (map_build.assets / 'memories' / 'Demo126_0.jpg').read_bytes() == b'first photo'
