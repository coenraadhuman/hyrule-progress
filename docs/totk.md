# Tears of the Kingdom

*Tears of the Kingdom* (with [TotK Recomp](https://github.com/valentderah/totk-pc-recomp), game 1.2.1 or 1.4.3)
came over from [TotK Progress Map](https://github.com/phatnguyen-v1/totk-progress) as it was. It shares the page,
the server, settings, markers, the phone view and the readers for the game's file formats with *Breath of the
Wild*; its own code is in `src/python/hyrule_progress/games/totk/`.

The full setup has run on a real TotK Recomp install (game 1.4.3, `RSDB/*.Product.143`) in English: it accepted the
install, read `romfs.bin`, drew the tiles, and built the icons, map data, quests and outfits, and the page showed
them with a new save (nine seconds in, nothing done yet). Saves further into the game are still to check. This page
lists what is still to do before it can be called ready.

## Check against real game files and saves

Each of these is covered by tests on made-up files. Built from the real game files so far: the map data (152
shrines, 120 lightroots, 800 Korok seeds and 100 Korok friends, 15 Skyview Towers, 12 Dragon's Tears and the rest),
253 quests (85 with a prerequisite) and 135 armor pieces in 52 sets with their 135 pictures. Still to check:

- **Setup in other languages:** the full build has run in English and Japanese (the same counts, names in
  Japanese); the others are still to check.
- **Finding the install on its own** (`install.py`): the install was picked by hand; finding it through TotK
  Recomp's `setup.json` is still to check.
- **Map tiles** (`maptiles.py`): the Sky, Surface and Depths tiles draw and join up; still to check is the choice
  between each tile's variants (revealed or not, before or after the story changes it) against saves further in.
- **Map data** (`build_mapdata.py`): every category's save flags against real saves, and its positions on the map.
  The stables' and Tech Labs' `IsVisitLocation` flags are still to check against a save that has visited them.
- **Icons** (`build_icons.py`): every recipe's texture name in `__Combined.bntx`, the item icons and the
  compendium pictures.
- **Quests** (`build_quests.py`, `questlog.py`): each quest's status and step, and the prerequisite logic, against
  real saves.
- **Outfits** (`build_outfits.py`): pieces had and carried, and upgrade materials, against real saves; the two
  pieces with no source found (Zora Armor, Lightning Helm).
- **Saves** (`savefile.py`): a new 1.4.3 save reads without errors (Link's position, nothing done, 2 pieces
  had); still to check is every flag against saves at different points in the game, and game version 1.2.1.
- **The page:** the layer switch, the summary, Link's marker, and the quests and outfits tabs work on the real
  build with no errors; still to check are search, spoiler-free mode, the target and the phone view.

## Rebuild from the game files

The schema stones are placed by the event flows (`Event/EventFlow/*.bfevfl.zs`, read with
[evfl](https://github.com/leoetlino/evfl), `core/eventflows.py`) that hand each out through a `GetPouchContent` sub-flow
(`ActorName`): where the Steward Construct the flow is named after stands, or where its quest starts.

The project's rule is that nothing taken from the game is in the repository (see `CLAUDE.md`). These tables came
over hard-coded and must be read from the game files instead, so they come out in the player's language:

- `bosses.py`: `BOSSES` (actor name parts to categories: fine as *how to find things*, but check them).
- `koroks.py`: the English Korok puzzle names in `HIDE_TYPES`.

One value stays in the code because the game files can't say which it is: the play time's hash in a save
(`savefile.py`, `PLAYTIME_HASH`). GameData/GameDataList lists it only by its hash, as an unnamed `UInt`, and no name
for it is known (the other save values are looked up by `mmh3('<name>')`). Once its name is found, look it up the
same way.

## Not there yet

- **Teleport:** TotK Recomp's connection for map apps only reads, so the map follows Link live
  ([Live position](features/live.md#tears-of-the-kingdom)) but can't move him.
- **Translations:** the app's own words for Tears of the Kingdom are in English only
  (`src/web/games/totk/i18n/USen.json`).
- **`--save-dir`** applies to whichever game is shown, not to one game.
- **Screenshots:** the docs show Breath of the Wild only; Tears of the Kingdom's need its real game files.

## What each Skyview Tower uncovers (`towerregions.py`)

- Surface (`G`) and sky (`S`) tiles come in a version for every set of the towers that uncover them, a letter per
  tower (`_TF`: the first uncovered, the second not), some also in world states (`_A`, `_B`; A is drawn). The
  blueprint (all `F`) is drawn to `blueprint/<layer>/<lod>`. The Depths (`U`) have one version: their darkness is
  lit around the Lightroots instead.
- `UI/Map/MainFieldOpenMask/G_OpenMask_<NN>.bntx.zs` is the region of `Tower<NN>` (white in alpha), a whole number
  of 135 px tiles wide and high, with nothing saying where it lies. It is laid where it best matches the towers'
  parts of the 135 px tiles under it (a tower's part: where the version with only its letter `T` looks like the
  uncovered tile rather than the blueprint). On the user's files all 15 lie around their own tower and cover the
  surface with no gap.
- `S_OpenMask_<NN>[_A|_B]` are the same size as the surface's and lie wholly inside them (only the islands of each
  region), so the surface's regions serve the sky too: `reveal/surface/` and `reveal/sky/` hold the same masks.
- The layout (`Common.Product.140.Nin_NX_NVN.blarc.zs`, `Pa_AppMapOpenEf*`) only has the animation's panes, not the
  masks' places.

## How the Lightroots light the Depths (`depthsmask.py`, `src/web/core/depthsmask.ts`)

- The settings are in `Pack/Bootup.Nin_NX_NVN.pack.zs`, `System/GameGraphics/ModelSceneExtensionParam/
  Default.game__gfx__ModelSceneExtensionParam.bgyml`, `MinusFieldMapMaskParam`: `ArrivalPointMaskParam` entry i
  (152, of which 120 are used) is `CheckPoint<i>`'s `PlusMetaballScale` (lit) and `MinusMetaballScale` (unlit), and
  `ExtendArrivalPointList` holds 11 spots (`Position`, `Radius`, `LinkArrivalPointIndexList`) lit once all their
  Lightroots are. Setup writes them as each Lightroot's `metaball` and `lit_spots` in `map_data.json`.
- The rest is the game's code (its program, `exefs/main`, read with Ghidra), not data: the page does the same. Each
  Lightroot measures the distance to its nearest other one (10 km at most); lit, it is a metaball reaching half of that
  times its lit scale, unlit a dark one reaching 0.3 of it times its unlit scale; a spot reaches 50 m a unit of
  `Radius`. A ball's value is 1.09 at its middle and falls off as `exp(-ln(1.09 / 0.5) * distance / reach)`; values add
  up and the map is lit where they pass 0.5, so a ball on its own is lit to its reach and close ones join. The mask is
  500 x 400 pixels of 20 m over x -5000..5000, z -4000..4000; the game adds the balls of the 1000 m tiles within 3, the
  page those within 3.5 km. That is millions of values, so the page works them out in the mask worker
  (`map/maskworker.ts`), as it lays the towers' masks: about 0.15 s on a Ryzen 9 3900X, while the map keeps moving.
- Not checked against the game: the graphics chip code that turns the values into the map (`minus_field_light_map`,
  `minus_field_map_mask` in `AglShader.sharcb`), so the 0.5 edge and the fall-off's shape are what the code that fills
  its inputs is built for; and a second value per Lightroot the game passes along with each ball, which may soften
  the edge.
