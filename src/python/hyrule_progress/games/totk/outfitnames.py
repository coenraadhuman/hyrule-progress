"""The app's own names for Tears of the Kingdom's armor sets and effects: the game has no text for them. Ported as
they were from TotK Progress Map (docs/totk.md: to be rebuilt from the game files)."""

import re

# set names (the game has no text for them), by ArmorParam SeriesName
SETS = {
    'Hylia': 'Hylian set',
    'HyliaArmor': "Soldier's set",
    'Climb': 'Climbing set',
    'Sheikah': 'Stealth set',
    'NightGlow': 'Radiant set',
    'Gerudo': 'Desert Voe set',
    'Goron': 'Flamebreaker set',
    'Rito': 'Snowquill set',
    'Zora': 'Zora set',
    'Rubber': 'Rubber set',
    'Power': 'Barbarian set',
    'Korok': 'Set of the Wild',
    'RoyalGuard': 'Royal Guard set',
    'Ancient': 'Divine Helms',
    'Dark': 'Dark set',
    'Phantom': 'Phantom set',
    'PhantomGanon': 'Evil Spirit set',
    'Tingle': "Tingle's set",
    'Kishin': 'Fierce Deity set',
    'OcarinaOfTime': 'Set of Time',
    'WindWaker': 'Set of the Wind',
    'TwilightPrincess': 'Set of Twilight',
    'SkywardSword': 'Set of the Sky',
    'Zelda1': 'Set of the Hero',
    'Awakening': 'Set of Awakening',
    'ChemicalFire': 'Ember set',
    'ChemicalIce': 'Frostbite set',
    'ChemicalElectric': 'Charged set',
    'Diving': 'Glide set',
    'LightEmission': "Miner's set",
    'MagicArmor': 'Mystic set',
    'NotSlippy': 'Froggy set',
    'UnderGround': 'Depths set',
    'Yiga': 'Yiga set',
    'Zonanium': 'Zonaite set',
    'Archaic': 'Archaic set',
}
# pieces without a SeriesName that belong together: actor number -> set
GROUPS = {
    **dict.fromkeys(('024', '025', '026', '027', '028', '029'), 'Gerudo jewelry'),
    **dict.fromkeys(('045', '055', '056', '1125', '022'), 'Monster masks'),
    **dict.fromkeys(('1043', '1044'), 'Archaic set'),
    **dict.fromkeys(('049', '141'), 'Boots'),
}
EFFECTS = {
    'ResistCold': 'Cold resistance',
    'ResistHot': 'Heat resistance',
    'ResistElectric': 'Shock resistance',
    'ResistBurn': 'Flame guard',
    'ResitLightning': 'Lightning proof',
    'SwimSpeedUp': 'Swim speed up',
    'QuietnessUp': 'Stealth up',
    'ClimbSpeedUp': 'Climb speed up',
    'AttackUp': 'Attack up',
    'AttackUpCold': 'Attack up (cold)',
    'AttackUpHot': 'Attack up (heat)',
    'AttackUpThunderstorm': 'Attack up (storms)',
    'SandMoveUp': 'Sand speed up',
    'SnowMoveUp': 'Snow speed up',
    'MiasmaGuard': 'Gloom resistance',
    'NightGlow': 'Glows at night',
    'LightEmission': 'Glow',
    'DivingMobilityUp': 'Skydive mobility up',
    'NotSlippy': 'Slip resistance',
    'RupeeGuard': 'Rupee padding',
    'DecreaseZonauEnergy': 'Zonaite charge up',
    'EnableUseSwordBeam': 'Master Sword beam up',
    'MaskMoriblin': 'Disguise (Moblins)',
    'MaskLizalfos': 'Disguise (Lizalfos)',
    'MaskLynel': 'Disguise (Lynels)',
    'MaskAll': 'Disguise (monsters)',
    'MaskBokoblin': 'Disguise (Bokoblins)',
    'MaskHorablin': 'Disguise (Horriblins)',
    'Disguise': 'Disguise',
}


def armor_number(actor):
    """'Armor_1043_Head' -> '1043' (None for an armor actor without a number)."""
    m = re.match(r'Armor_(\d+)', actor)
    return m.group(1) if m else None


def effect_label(kind):
    return EFFECTS.get(kind, re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', kind)) if kind and kind != 'None' else ''


def set_name(series, actor, name):
    """A piece's set: by its SeriesName, else the group its actor number is in, else its own name."""
    return SETS.get(series) or GROUPS.get(armor_number(actor)) or name
