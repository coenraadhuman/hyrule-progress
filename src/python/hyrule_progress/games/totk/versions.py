"""Which version of the drawing code drew the tiles and icons: the app checks them as it starts, so they live apart
from that code and the libraries it needs (a build runs in a process of its own, core/buildapart.py)."""

# Bump when the tile choice or drawing changes: installs then redraw their tiles. 2: complete sky tiles
# instead of transparent overlays (two sky tiles were brown squares). 3: pieces named by their place in the grid
# of pieces, as Breath of the Wild's are, so the page draws both games' tiles the same way. 4: the blueprint and
# what each tower uncovers.
TILES_VERSION = 4
# The detail levels the map uses, coarse to fine: 00 (3000 px a tile) is for zooming in as far as the game's own map.
LODS = ('02', '01', '00')
ICONS_VERSION = 3  # bump when the icon set or its drawing changes: the app then rebuilds it
