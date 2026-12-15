# Tears of the Kingdom

*Tears of the Kingdom* (with [TotK Recomp](https://github.com/valentderah/totk-pc-recomp), game 1.2.1 or 1.4.3)
came over from [TotK Progress Map](https://github.com/phatnguyen-v1/totk-progress) as it was. It shares the page,
the server, settings, markers, the phone view and the readers for the game's file formats with *Breath of the
Wild*; its own code is in `src/hyrule_progress/games/totk/`.

It has been tried only on made-up game files and saves so far. This page lists what is still to do before it can
be called ready.

## Check against real game files and saves

Each of these is covered by tests on made-up files, but none has read the real game yet:

- **Setup end to end:** finding a TotK Recomp install (`install.py`), reading `romfs.bin` and its zstd
  dictionaries (`gamefiles.py`), and the full build in each language the game has.
- **Map tiles** (`maptiles.py`): the ASTC tiles of the Sky, Surface and Depths, the choice between each tile's
  variants (revealed or not, before or after the story changes it), and the 3000 px level cut into pieces
  (`TILES_VERSION` 3, new here).
- **Map data** (`build_mapdata.py`): every category's positions, names and save flags.
- **Icons** (`build_icons.py`): every recipe's texture name in `__Combined.bntx`, the item icons and the
  compendium pictures.
- **Quests** (`build_quests.py`): the quest list, the steps, and the prerequisite logic evaluated against real
  saves.
- **Outfits** (`build_outfits.py`): sets, upgrade levels, where each piece is sold or found, and their pictures.
- **Saves** (`savefile.py`): every flag against saves at different points in the game, and game versions 1.2.1 and
  1.4.3.
- **The page:** the layer switch, the summary, popups, search, spoiler-free mode, the target, quests and outfits
  on built data, and the phone view.

## Rebuild from the game files

The project's rule is that nothing taken from the game is in the repository (see `CLAUDE.md`). These tables came
over hard-coded and must be read from the game files instead, so they come out in the player's language:

- `build_mapdata.py`: `SCHEMA_SITES` (which place gives which schema stone), `BOSSES` (actor name parts to
  categories: fine as *how to find things*, but check them), and the English Korok puzzle names in `HIDE_TYPES`.
- `build_outfits.py`: the English set names in `SETS`, the sets of pieces without a series name in `GROUPS`, and
  the English effect names in `EFFECTS`.
- `web/game.js`: the summary's totals of Korok seeds (900), shrines (152) and lightroots (120) are fixed numbers:
  count them from the built map data, as the Skyview Towers and Dragon's Tears already are (and as Breath of the
  Wild's are).

## Not there yet

- **Live position, target arrow and teleport:** TotK Recomp has no control port like Savage Wind's; Link is shown
  where the game last saved.
- **Translations:** the app's own words for Tears of the Kingdom are in English only
  (`games/totk/web/i18n/USen.json`).
- **`--save-dir`** applies to whichever game is shown, not to one game.
- **Screenshots:** the docs show Breath of the Wild only; Tears of the Kingdom's need its real game files.
