# Settings

**⚙** at the top of the panel changes the game ([Both games](both-games.md)), the game folder and the language
([Languages](languages.md)), and has *Open in Browser*, the [phone view](phone.md), the [live position](live.md) and the
update check. Each applies as soon as you change it; a different game folder, once picked, is set up with *Use This
Folder*. *Rebuild Map Data* builds the map, names, quests and outfits again from your game files (a minute or two), for
example after they changed; your saves and your own markers stay as they are. Close the window to stop the app; opening
the exe again while it runs brings the window to the front.

**Updates:** when a new version is out, a notice links to it (**⚙** → *Updates* turns the check off).

**Where the data lives:** settings and the data built from your game files are kept in
`%LOCALAPPDATA%\HyruleProgress` (Linux: `~/.local/share/HyruleProgress`, macOS:
`~/Library/Application Support/HyruleProgress`); delete that folder to reset. Hyrule Progress is made from BotW
Progress Map and TotK Progress Map: on first start it copies each game's settings from their folders
(`BotWProgressMap`, `TotKProgressMap`), and from BotW Progress Map your markers and its built data too (its map tiles
still fit, so setup only brings the map data up to date). Their folders stay as they were, so going back to either app
loses nothing; `app.log` says what was copied. Later, **⚙** moves markers between them
([BotW and TotK Progress Map](old-apps.md)).

**Portable mode:** to keep everything next to the exe instead (on a USB stick, say), create an empty file named
`portable.txt` next to `HyruleProgress.exe` (Linux: next to the binary or the AppImage; not on macOS). Settings, the built map data, the log and
the window's browser data then live in that folder, and **⚙** shows the folder with *(portable)*. To keep what you
already have, copy the contents of `%LOCALAPPDATA%\HyruleProgress` into that folder first. If the folder can't be
written to (e.g. inside `Program Files`), the app ignores `portable.txt` and uses the normal folder (`app.log` says
why).
