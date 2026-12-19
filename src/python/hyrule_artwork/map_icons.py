"""Generate the app's own map icons: src/web/core/icons/*.svg, and src/web/games/<id>/icons/ for those only one
game shows. Drawn for this project; no game art.

uv run python -m hyrule_artwork.map_icons
"""

from pathlib import Path

WEB = Path(__file__).resolve().parents[3] / 'src' / 'web'
OUT = WEB / 'core' / 'icons'
# the icons only one game shows, in that game's folder (the page lays it over the core's)
GAME_ONLY = {'botw': ('korok', 'tower', 'divine_beast', 'memory', 'zora_monument')}

# name: (badge color, glyph SVG in a 32x32 box, glyph color)
W = '#fff8e6'
# One icon a line: the formatter leaves this table alone.
# fmt: off
ICONS = {
    'korok': ('#c98a2b', '<path d="M16 6c6 4 8 10 3 18-1 1-2 2-3 2s-2-1-3-2C8 16 10 10 16 6z"/><path d="M16 9v15" stroke="#7a4f12" stroke-width="1.6" fill="none"/>', W),
    'shrine': ('#d9822b', '<path d="M8 24V14a8 8 0 0 1 16 0v10z"/><rect x="6.5" y="23.5" width="19" height="3" rx="1"/><path d="M12.5 23.5v-9a3.5 3.5 0 0 1 7 0v9z" fill="#6b3a0c"/><circle cx="16" cy="17.5" r="2" fill="#ffd28a"/>', W),
    'tower': ('#2f7fb0', '<path d="M13 27l1.5-15h3L19 27z"/><path d="M9 12h14l-3-5h-8z"/><circle cx="16" cy="9" r="1.6" fill="#2f7fb0"/>', W),
    'divine_beast': ('#3b8f9a', '<circle cx="16" cy="16" r="9" fill="none" stroke-width="2.4"/><circle cx="16" cy="16" r="3.5"/><path d="M16 4v5M16 23v5M4 16h5M23 16h5" stroke-width="2.2" stroke-linecap="round" fill="none"/>', '#e6fbff'),
    'location': ('#8a7d64', '<path d="M16 5a7 7 0 0 1 7 7c0 6-7 14-7 14S9 18 9 12a7 7 0 0 1 7-7z"/><circle cx="16" cy="12" r="2.6" fill="#8a7d64"/>', W),
    'great_fairy': ('#c2549a', '<path d="M16 9c-6-6-12-1-8 5 2 3 6 3 8 1 2 2 6 2 8-1 4-6-2-11-8-5z"/><path d="M16 15v11" stroke-width="2.2" stroke-linecap="round" fill="none"/><circle cx="16" cy="12" r="2"/>', W),
    'hinox': ('#9a3b2e', '<ellipse cx="16" cy="16" rx="10" ry="7"/><circle cx="16" cy="16" r="4" fill="#9a3b2e"/><circle cx="16" cy="16" r="1.8"/>', W),
    'talus': ('#7d7466', '<path d="M8 24l2-9 6-6 6 4 3 11z"/><path d="M13 16l3-2 3 3" stroke="#7d7466" stroke-width="1.6" fill="none"/>', W),
    'molduga': ('#b8863b', '<path d="M4 20c4-6 8-6 12 0s8 6 12 0" fill="none" stroke-width="3" stroke-linecap="round"/><path d="M10 13l3-5 3 5" />', W),
    'lynel': ('#a3442a', '<path d="M7 25l3-9 6-7 6 7 3 9z"/><path d="M10 10l2-5 2 4M22 10l-2-5-2 4" stroke-width="1.8" fill="none"/><circle cx="13.5" cy="16" r="1.4" fill="#a3442a"/><circle cx="18.5" cy="16" r="1.4" fill="#a3442a"/>', W),
    'armor_chest': ('#5a6fa8', '<rect x="6" y="12" width="20" height="13" rx="2"/><path d="M6 15a10 6 0 0 1 20 0z"/><path d="M12 16h8v5l-4 2-4-2z" fill="#5a6fa8"/>', W),
    'treasure_chest': ('#9b6a2c', '<rect x="6" y="12" width="20" height="13" rx="2"/><path d="M6 15a10 6 0 0 1 20 0z"/><rect x="14" y="15" width="4" height="5" rx="1" fill="#9b6a2c"/>', W),
    # an album photo with a mountain in it
    'memory': ('#b8893a', '<rect x="7" y="9" width="18" height="14" rx="1.5"/><path d="M9.5 20.5l4.5-6 3 4 2-2.5 3.5 4.5z" fill="#b8893a"/><circle cx="20.5" cy="13" r="1.6" fill="#b8893a"/>', W),
    # a stone tablet with lines of writing
    'zora_monument': ('#3f8f9e', '<path d="M9 25V11a7 7 0 0 1 14 0v14z"/><path d="M12 13h8M12 16.5h8M12 20h6" stroke="#3f8f9e" stroke-width="1.6" stroke-linecap="round"/>', W),
    # the Sheikah eye
    'tech_lab': ('#2f6db0', '<path d="M5 16c3-5 7-7 11-7s8 2 11 7c-3 5-7 7-11 7s-8-2-11-7z"/><circle cx="16" cy="16" r="3.6" fill="#2f6db0"/><path d="M16 23v4" stroke-width="2"/>', W),
    # a horse's head (Malanya)
    'horse_god': ('#7c5aa6', '<path d="M11 25l1.5-7-3.5-1.5 2-5.5 5-4 2.5 1 4 6-2 1.5-3-2-1 4 2.5 7.5z"/>', W),
    # a dragon's head with its horns
    'dragon': ('#3f8a6a', '<path d="M8 24c1-5 3-8 7-9l-4-6 6 4 1-6 2 7c3 1 5 3 5 6l-4 1-2-2-3 3-3-1-1 3z"/><circle cx="19.5" cy="15.5" r="1.3" fill="#3f8a6a"/>', W),
    # places to use: a stable's roof and door, a Goddess Statue with her wings, a pot over the fire
    'stable': ('#9a7442', '<path d="M5.5 16 16 7l10.5 9h-2.5v9h-15v-9z"/><path d="M13 25v-6a3 3 0 0 1 6 0v6z" fill="#9a7442"/>', W),
    'goddess_statue': ('#5f86b8', '<circle cx="16" cy="8.5" r="3"/><path d="M16 12c-3 0-5 2-5.5 5l-1.5 9h14l-1.5-9c-.5-3-2.5-5-5.5-5z"/><path d="M9 14.5c-2-1.5-3.5-3.5-3.5-6 2.5.5 4.5 2 5.5 4z"/><path d="M23 14.5c2-1.5 3.5-3.5 3.5-6-2.5.5-4.5 2-5.5 4z"/>', W),
    'cooking_pot': ('#c46a32', '<path d="M7 13h18c0 6-3.5 10-9 10s-9-4-9-10z"/><rect x="5" y="11" width="22" height="2.4" rx="1.2"/><path d="M12 9.5c0-2 1.5-2 1.5-4M16 9.5c0-2 1.5-2 1.5-4M20 9.5c0-2 1.5-2 1.5-4" stroke-width="1.4" fill="none" stroke-linecap="round"/>', W),
    # Link's last saved position
    'player': ('#e0a400', '<path d="M16 5l8 20-8-5-8 5z"/>', W),
}
# fmt: on


def svg(color, glyph, glyph_color):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        f'<circle cx="16" cy="16" r="15" fill="{color}" stroke="#141414" stroke-width="1.5"/>'
        f'<g fill="{glyph_color}" stroke="{glyph_color}" stroke-width="0">{glyph}</g></svg>\n'
    )


def folder(name):
    game = next((g for g, names in GAME_ONLY.items() if name in names), None)
    return WEB / 'games' / game / 'icons' if game else OUT


def main():
    for name, (color, glyph, gcolor) in ICONS.items():
        out = folder(name)
        out.mkdir(parents=True, exist_ok=True)
        (out / f'{name}.svg').write_text(svg(color, glyph, gcolor), encoding='utf-8')
    print(f'{len(ICONS)} icons -> {WEB}')


if __name__ == '__main__':
    main()
