"""Which version of the drawing code drew the tiles and icons: the app checks them as it starts, so they live apart
from that code and the libraries it needs (a build runs in a process of its own, core/buildapart.py)."""

# Bump when the tile choice or drawing changes: installs then redraw their tiles.
TILES_VERSION = 3  # 2: the 3000 px level (00), cut into pieces, 3: the blueprint and what each tower uncovers
ICONS_VERSION = 1  # bump when the icon set or its drawing changes: the app then rebuilds it
