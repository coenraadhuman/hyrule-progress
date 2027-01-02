# Hyrule Progress

![The map on a PC beside its panel, on a tablet held upright with a shrine's popup, and on a phone with its panel pulled up halfway from the bottom](docs/screenshots/devices.webp)

A live progress map and quest tracker for the Zelda the native PC ports:

- *Breath of the Wild* with
[Savage Wind Recomp](https://github.com/Revivedx/SavageWindRecomp)
- *Tears of the Kingdom* with
[TotK Recomp](https://github.com/valentderah/totk-pc-recomp)

It reads your save and shows on the map of Hyrule
what you have and haven't found. Everything it shows is read from your own game files, in your game's language.

> [!NOTE]
> Hyrule Progress is one app made from these two amazing apps by [phatnguyen-v1](https://github.com/phatnguyen-v1): [BotW Progress Map](https://github.com/phatnguyen-v1/botw-progress) and
[TotK Progress Map](https://github.com/phatnguyen-v1/totk-progress). These two apps grew from the same code and drifted apart.
One app means less code, fewer bugs, and every improvement reaching both games.

> [!IMPORTANT]
> No game files are included. You need your own legally obtained copy of the games from your own Nintendo Switch. This project does not provide game files, keys, firmware, dumping or decryption tools, or instructions on how to obtain them. 

## Features

### Shared

> [!TIP]
> Features to keep your game experience and avoid spoilers:
> - **[Spoiler-free mode](docs/features/spoiler-free.md):** what you haven't found as a plain **?**, the map only as your
  towers uncovered it, and no hints, loot, hidden quest goals, quests not started or armor you don't have, each a
  setting of its own. A game opened for the first time
  starts with all of them on, every layer hidden and no quest targets pinned.
> - **[Uncovered by your towers](docs/features/map-reveal.md):** the map shows the game's blueprint wherever you
  haven't activated that region's tower yet, and the Depths dark beyond your lit Lightroots, as the game's own map
  does, with what you haven't found there hidden.

- **[Both games in one app](docs/features/both-games.md):** the panel says which game is shown, and the button under the
  title switches to the other; each keeps its own data, markers and settings.
- **[The map](docs/features/map.md)** at the game's full detail: Korok seeds (with their puzzle), shrines, towers, Great
  Fairies, locations, bosses (by name, with a Hinox's necklace) and every chest (with what's inside and how it's
  hidden), found or not. Place names show as you zoom in.
- **[Search](docs/features/search.md):** type a place's name and pick it from the list to fly there on the map.
- **[Quests](docs/features/quests.md):** all of them, with their status, the adventure log text and where to go next.
- **[Armor](docs/features/outfits.md):** every armor piece, where to buy or find it, and what upgrading takes.
- **[My markers](docs/features/my-markers.md):** mark your own spots on the map (*Add a Marker* in the legend), with a
  title, a note, a color and an icon.
- **[Your language](docs/features/languages.md):** the app and the map in any of the game's languages, from English to
  Traditional Chinese.
- **[Stables, Tech Labs and services](docs/features/stables-and-services.md):** Stables, Ancient Tech Labs, Malanya,
  Goddess Statues and cooking pots.
- **[Mini map](docs/features/mini-map.md)** on top of the game, and a view on your **[phone or tablet](docs/features/phone.md)**
  or another computer, of either game (read-only, or adding markers if you allow it).
- **[BotW and TotK Progress Map](docs/features/old-apps.md):** import their markers and settings, and export your
  markers back to BotW Progress Map (**⚙**).

### Breath of the Wild

- **[More layers](docs/features/botw-layers.md):** Divine Beasts, Captured Memories with their photos, Zora Stone
  Monuments, and the dragons and the routes they fly. Popups say how a shrine is hidden.
- **[The DLC](docs/features/dlc.md):** found in your game files on its own: its shrines, chests, quests and armor
  are in the app, each marked DLC.
- **[Quests](docs/features/quests.md):** all 152 (134 without the DLC).
- **[Live position](docs/features/live.md):** start the game from the app and the map follows Link while you play. Set a
  **target** and an arrow shows the way; **teleport** to any spot on the map.

### Tears of the Kingdom

- **[The Sky, Surface and Depths](docs/features/totk.md)**, each its own map.
- **[More layers](docs/features/totk.md):** lightroots, caves, wells, chasms, Bubbuls, Skyview Towers, Sage's Wills, old
  maps, schematics, Addison's signs, Dragon's Tears, and the dragons and the routes they fly.
- **[Live position](docs/features/live.md#tears-of-the-kingdom):** with TotK Recomp's connection for map apps on (0.6.0
  or newer), the map follows Link on the Sky, Surface or Depths while you play, and the target arrow shows the way.

## Get started

You need Savage Wind set up with your Breath of the Wild game files (game version 1.9.0, with or without the DLC),
or TotK Recomp with your Tears of the Kingdom game files (game version 1.2.1 or 1.4.3).

1. Download `HyruleProgress.exe` from [Releases](../../releases/latest) and double-click it (it isn't code-signed:
   *More info* → *Run anyway*). On Linux or a Steam Deck in Desktop Mode: `HyruleProgress-linux-x86_64` or the
   AppImage `HyruleProgress-linux-x86_64.AppImage`, `chmod +x` it and run it (or let
   [Gear Lever](docs/gear-lever.md) put it in your app menu and keep it up to date). Or
   [run it from source](docs/development.md) (Python 3.14 or newer, with uv), as on a Mac for now.

   Experimental: an AppImage for Linux ARM64 (`HyruleProgress-linux-aarch64.AppImage`).
2. Pick the game and your Savage Wind or TotK Recomp folder on the setup page (the app usually finds it).
3. Click **Set Up**. It builds the map, collectibles and quests from your game files (a minute or two), then the
   map opens with your progress.

It only reads your game and save files and never writes to them. Settings and the data built from your game files
are in `%LOCALAPPDATA%\HyruleProgress` (Linux: `~/.local/share/HyruleProgress`, macOS:
`~/Library/Application Support/HyruleProgress`); delete that folder to reset. Coming from BotW Progress Map or TotK
Progress Map, your settings (and BotW's markers) are copied from them on first start; their own folders stay as they
were, and **⚙** imports from and exports to them later too.

## Documentation

- [Live position, target and teleport](docs/features/live.md)
- [Gear Lever](docs/gear-lever.md): the AppImage in your Linux app menu, updated from the releases
- [How it works](docs/how-it-works.md): what is read from which game file, and the save format
- [Development](docs/development.md): running from source, building, releases
- [Benchmarks](docs/benchmarks.md): how fast it sets up and serves the map, against the apps it was made from
- [Tears of the Kingdom](docs/totk.md): what is in, and what still has to be checked or rebuilt
- [Forks](docs/forks.md): features first made in forks of this app, and how they came in
- [Changelog](CHANGELOG.md)

## Thanks

- To [phatnguyen-v1](https://github.com/phatnguyen-v1) for the amazing [BotW Progress Map](https://github.com/phatnguyen-v1/botw-progress)
  and [TotK Progress Map](https://github.com/phatnguyen-v1/totk-progress), the two apps Hyrule Progress is made from.
