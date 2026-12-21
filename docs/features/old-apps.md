# BotW and TotK Progress Map

Hyrule Progress is made from [BotW Progress Map](https://github.com/phatnguyen-v1/botw-progress) and
[TotK Progress Map](https://github.com/phatnguyen-v1/totk-progress). On first start it copies their settings, and BotW
Progress Map's markers, from their folders ([Settings](settings.md)). After that, **⚙** → *Your BotW Progress Map* (or
*Your TotK Progress Map*, for the game shown) moves markers between the two apps whenever you like.

![Settings with the BotW Progress Map step: where it was found, its 12 markers, and the Import and Export buttons](../screenshots/old-apps.webp)

- **Import** adds the old app's markers to yours. A marker you already have stays as it is, so importing twice adds
  nothing new.
- **Export** adds your markers to the old app's, so BotW Progress Map shows them too when you go back to it. Its own
  markers stay as they are. If its folder isn't there (you never used it on this PC, or you upgraded before Hyrule
  Progress copied instead of moved it), export creates it.
- **Settings:** if the game shown isn't set up in Hyrule Progress yet, import also takes the old app's game folder,
  languages and Play settings, and sets the game up from them (a minute or two). The setup page shows the step too
  then, so picking the other game in **⚙** → *Game* and clicking **Import** is all it takes.

TotK Progress Map has no markers of its own, so for *Tears of the Kingdom* there is only **Import**, for its settings.

The step shows only in the installed app: running from source or [portable](settings.md), there is no old app folder
to look in. Both apps keep their data in the same place: `%LOCALAPPDATA%\BotWProgressMap` and
`%LOCALAPPDATA%\TotKProgressMap` (Linux: `~/.local/share/`, macOS: `~/Library/Application Support/`). Import and export
happen on the PC that runs the app; [other devices](phone.md) can't use them.
