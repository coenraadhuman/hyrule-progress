# Development

## Run from source

Needs [uv](https://docs.astral.sh/uv/getting-started/installation/) and [bun](https://bun.sh). uv gets the Python
in `.python-version` and the packages in `pyproject.toml` (pinned in `uv.lock`) into `.venv` on the first run. bun
builds the page from `src/web/` (with its map library, [OpenLayers](https://openlayers.org/), pinned in `package.json`
and `bun.lock`) into `src/python/hyrule_progress/core/web/` (not committed), where the app serves it from. In the
repository folder:

```
uv run hyrule-progress    # opens the app window (or http://localhost:8788/) and walks you through setup
```

Started from source, the app builds the page first when it changed (`core/webbuild.py`: `bun install` the first time,
then `bun run build:web`), so a change to `src/web/` shows the next time it starts; while it runs, `bun run build:web`
and a reload show it. The packaged app has the page built in. The tests don't need bun.

The map draws its markers with WebGL, so the browser uses the graphics card when it has one.

All the Python is in `src/python/`, one package a folder: the app, `hyrule_progress` (the one package built and
shipped), and the tools next to it, run with `uv run python -m <package>`: `hyrule_bench` (the benchmark, see
Benchmarks), `hyrule_screenshots` (see Screenshots), `hyrule_devices` (see Phones and tablets), `hyrule_release` (the
version, the release notes and the AppImage) and `hyrule_artwork` (the app's icon and map icons). Tests are in
`tests/python/<package>/`, laid out like the package (`tests/python/hyrule_progress/core/test_saves.py` tests
`core/saves.py`), with the made-up games and files they share in `tests/python/hyrule_progress/`.

The page is in `src/web/`, in TypeScript, laid out like the app: `core/` (`index.html`, `main.tsx` that starts it,
`style.css`, the words in `i18n/`, the icons, and its modules) and each game's part in `games/<id>/`. `build.ts`
builds it with bun into the app's package (`app.js` and `app.css`, and each game's `game.js`). In `core/`, the state
is signals ([Preact Signals](https://preactjs.com/guide/v10/signals/), `state.ts`); the side panel, the setup and the
buttons on the map are [Preact](https://preactjs.com/) components (`panel/`, `settings/`, `ui/`); the map is
[OpenLayers](https://openlayers.org/), imported where it is used, in `map/`, which draws from the state. The panel
never reaches into the map: it asks through `commands.ts`, which `map/` fills in. `testing.ts` gives scripts
(`hyrule_screenshots`, `hyrule_bench`) `window.hyrule`: the map, where things are on the screen, and when the page is
ready.

The app's code is the `hyrule_progress` package in `src/python/hyrule_progress/`:

- `core/`: what every game shares: starting the app (`server.py`, with the log set up in `applog.py` and a second
  launch handed to the first in `running.py`), its window and the mini map (`appwindow.py`, `windowplace.py`,
  `menuguard.py`), the folder and file windows (`dialogs.py`), ▶ Play (`launcher.py`, `unbundle.py`), the update
  check (`updates.py`) and the phone view (`lan.py`); the page's routes (`api/`, Starlette: one module per part of the page, each route a function of the request's context and call (`api/routing.py`), thin
  calls into `state.py`, with the checks every request passes in `api/guard.py`, and `api/push.py`: the WebSocket
  that pushes the page what changed, woken by `changes.py` when a save is written or the setup job moves), served with the built map files by
  Granian, the Rust web server, from a thread of its own (`embedded.py`: its embedded mode is marked experimental,
  so `pyproject.toml` pins its version); the page's words (`i18n.py`); what the core needs from a game (`game.py`:
  `Game`) and what the two PC ports share of it (`port.py`: `PortedGame`, finding installs, saves and languages
  through the game's own modules, and the build order: tiles, icons, then map data, quests and outfits). Also the
  readers both games' files use (`gamefiles.py`: SARC, MSBT, BYML; `yaz0.py`; `texture.py`: BNTX textures), the map
  tiles' grid and pieces (`tiles.py`), drawing map icons (`icons.py`), the outfit list's pictures and where to get
  each piece (`outfiticons.py`, `outfitsources.py`: one source per kind, seller and spot, named after its town),
  where a quest starts (`quests.py`), locale tags to game languages (`gamelang.py`), what both read alike from a save
  and the answer it makes (`progress.py`), where things live (`paths.py`), your own markers (`usermarkers.py`), the file
  cache, building the page when run from source (`webbuild.py`) and the built page it serves (`web/`), stamped so the
  browser keeps its copy and gzipped once per file (`served.py`: a repeat open moves about 70 KB instead of 1.8 MB). `state.py` is
  what the server asks: the game shown, setup and its build job, the language; with the build job itself and whether a
  build is current in `setupjob.py`, the language of names and quests in `language.py`, the saves in `saves.py`, the
  page's view settings in `prefs.py`, config.json in `config.py` and JSON files read and written whole in `jsonfile.py`.
- `games/botw/` and `games/totk/`: one game each, a `PortedGame` in `game.py`: finding its installs and saves
  (`install.py`), reading the save (`savefile.py`: `load` gives a `progress.Save`), its game files and languages
  (`gamefiles.py`, `gamelang.py`), and building the map data, quests, outfits, icons and tiles from them
  (`build_*.py`, `maptiles.py`; the builders hand parts to modules of their own, such as `armory.py`,
  `chesthints.py`, `dragons.py`, `koroks.py`, `mapactors.py`, `mapplaces.py`, `outfitsources.py` and
  `prerequisites.py` in both games, `mapsections.py`, `memories.py` and `shrineseals.py` in Breath of the Wild,
  each saying what it reads in its first lines; Breath of the Wild's builders share their command line in `cli.py`).
  Its part of the page is in `src/web/games/<id>/`: `game.ts` (its layers, categories, words and summary), its
  icons and its own words in `i18n/`, served before the core's.

The core never imports a game's own modules: `games/__init__.py` lists the games and the core reaches each through
its `Game`. Each game keeps its data, markers and settings apart (`games/<id>/` in the data folder, `games.<id>` in
`config.json`); the button under the panel's title, or *Settings* → *Game*, switches between them. The `hyrule-progress` command is defined in `pyproject.toml`
(`[project.scripts]`); `uv run python -m hyrule_progress` starts the same app.
Running from source keeps its data (`assets/`, settings, log) in the repository folder.

Options: `--save-dir DIR` reads saves from another folder (one with `<slot>/game_data.sav`, or TotK's
`slot_0N/progress.sav`; for whichever game is shown), `--port`, `--browser`, `--no-browser`. `BOTW_DIR` points the
folder search at your Savage Wind data folder, `TOTK_DIR` at your TotK Recomp folder.

Packages: `uv add <package>` (or `uv remove`) changes `pyproject.toml` and `uv.lock` together; commit both.
`uv lock --upgrade` moves the pins to the newest versions.

Before committing, run the checks (settings in `pyproject.toml`). The Check workflow runs the same on every pull
request and, on every push to `main`, as the first job of the release workflow: nothing is built or released unless
they pass.

```
uv run ruff check --fix     # lint (Ruff)
uv run ruff format          # format: 120 columns, single quotes
uv run ty check             # types (ty), for Windows and Linux code alike
uv run pytest --cov         # tests in tests/python/, with coverage
uv run habit-hooks          # code habits (habit-hooks); run bun install once first, for jscpd
bun run typecheck           # the page's types (tsc)
bun test                    # the page's tests, beside its code in src/web
```

The page's tests sit beside what they test (`panel/Quests.test.tsx` for `panel/Quests.tsx`) and run in bun with
[happy-dom](https://github.com/capricorn86/happy-dom) for a page, components rendered with [Testing
Library](https://testing-library.com/docs/preact-testing-library/intro/). `src/web/test/` holds what they share: a
made-up game (`fake-game.ts`) and answers in place of the server (`fake-api.ts`), so no test needs the app, the network
or anything from the game. `bun test --coverage` shows what they reach. The check on GitHub runs them in a new random
order each time (`bun test --randomize`), so each test sets up the signals it reads instead of counting on what an
earlier test left; when it fails there, `bun test --randomize --seed=<n>`, with the seed from its output, repeats that
order. The map itself is checked in a real browser (see Testing in `CLAUDE.md`).

[habit-hooks](https://github.com/habit-hooks/habit-hooks) looks for structural smells: functions that are too long
or too complex, too many parameters, deep nesting, oversized files, unused code and dependencies, duplicated code.
It runs Ruff and deptry (from the dev group) on the Python in `src/python/` and `tests/python/`; eslint, knip and
ts-morph (from `package.json`, run by node) on the page's TypeScript in `src/web/`; and jscpd on both. Settings are
in `.habit-hooks/config.toml` (which folders each tool reads), `knip.json` (where the page starts, so it can tell
unused code) and `.jscpd.json`. `typescript` in `package.json` is the TypeScript 6 API that typescript-eslint and
ts-morph read, since TypeScript 7 ships none yet; `tsc` is TypeScript 7 (`@typescript/native`).
Each finding comes with advice on how to fix it. The smells already in the code when it was added are snoozed:
`.habit-hooks/snooze.json` lists their files, so only new ones fail the check. After refactoring a snoozed file, take
its snooze out again:

```
uv run habit-sensors --all --no-snooze | uv run habit-snooze --prune   # drop snoozes that no longer find anything
uv run habit-snooze --list                                             # what is still snoozed
```

Snoozing a new finding (`uv run habit-sensors --all | uv run habit-snooze --snooze`) is the owner's decision, not a
way to make the check pass.

The project uses Python 3.14 (`.python-version`; `requires-python` and Ruff's `target-version` follow it). uv
downloads it if your system doesn't have it.

Tests never use the game's files or a real save: they build what they need in a temporary folder from made-up
values.

## Building the app

[PyInstaller](https://pyinstaller.org/) builds the app for the system it runs on, from `hyrule-progress.spec`
(PyInstaller's build file: what goes in, and the differences per system):

```
uv run --locked --group build pyinstaller --noconfirm --clean hyrule-progress.spec
```

| System | `dist/` | Release |
|---|---|---|
| Windows x64 | `HyruleProgress.exe` (one file, the map in its own window) | supported |
| Linux x86_64 | `HyruleProgress-linux-x86_64` (one file, the map in the browser) | supported |
| Linux x86_64 | `HyruleProgress/` (one folder), for the AppImage | supported |
| Linux aarch64 | `HyruleProgress/` (one folder), for the AppImage | experimental |
| macOS, Apple Silicon | `Hyrule Progress.app` | not released for now: GitHub's macOS runners keep failing the job |

The AppImage is made from the one-folder build with [appimagetool](https://github.com/AppImage/appimagetool)
(download it for your machine): `uv run python -m hyrule_release.appimage --appimagetool ./appimagetool-x86_64.AppImage`
writes `dist/HyruleProgress-linux-<arch>.AppImage` (the `.desktop` file and `AppRun` are in `packaging/linux/`).

These are the systems Savage Wind runs on (Windows and Linux x86-64; Linux ARM64 and Apple Silicon Macs
experimentally). Build Linux on the oldest system to support: the app needs its glibc or newer (the release builds
on Ubuntu 22.04: glibc 2.35, as Savage Wind). The release workflow builds each in its own job and smoke-tests it; an
experimental build that fails leaves its file out of the release instead of stopping it. The macOS job is out of the
workflow for now (`release.yml` says how to bring it back); the spec still builds the app on a Mac.

## Game data stays out of the repository

Everything the app shows about the game is extracted from the user's own game files at setup, into `assets/`, which
is never committed. Nothing derived from the game goes in the repository, not even small tables. The rules, and what
to bump when the build's output changes (`DATA_VERSION`, `TILES_VERSION`), are in [`CLAUDE.md`](../CLAUDE.md). What
is read from where: [How it works](how-it-works.md).

Test changes against real game files in a scratch folder (`uv run hyrule-progress --port 8791 --save-dir <saves>` from a
copy of the repository), and never commit what is built from them.

## Screenshots

`hyrule_screenshots` (`src/python/hyrule_screenshots/`) takes every picture in `docs/screenshots/` again (the rules are in
[`CLAUDE.md`](../CLAUDE.md)), for both games, from a scratch copy that runs with your game files and real saves:

```
uv run --group tools python -m hyrule_screenshots http://localhost:8791 docs/screenshots
```

It switches that copy to each game in turn, and frames every shot around where Link last saved. The page's settings and
your own markers are made up in the browser and never written back.
The live shot (`totk_live.webp`) answers the app as TotK Recomp would, on its port 127.0.0.1:7777, with Link a few steps
from the save's spot (`live.py`): close TotK Recomp first, so the port is free.
The languages shot switches Breath of the Wild to Traditional Chinese (rebuilding its names, a minute or two) and back.
The browser needs a font with Chinese characters for it (Noto Sans CJK, `fonts-noto-cjk` on Debian and Ubuntu), or the
text shows as empty boxes.

## Phones and tablets

`hyrule_devices` (`src/python/hyrule_devices/`) checks the page on phones and tablets held upright and sideways, and on
two computers (`screens.py`), against a running scratch copy:

```
uv run --group tools python -m hyrule_devices http://localhost:8791 [<folder for a picture of each screen>]
```

On each it checks that the page shows no errors and is no wider than the screen, that the panel sits beside the map, is
a drawer or (a phone held upright) a sheet as it should be (`layout.ts`) and opens and closes, that the bottom of every tab can be scrolled to, and on
a touch screen that every control is at least 44 px and a held finger opens the map's menu (`checks.py`). It prints a
line a screen and ends with 1 when something is wrong. As for the screenshots, the page's settings and your own markers
are made up in the browser and never written back. Run it after a change to the page's layout or controls.

## Translations

The page's own words are in `src/web/core/i18n/<code>.json` and each game's in `src/web/games/<id>/i18n/<code>.json`,
English (`USen.json`) the source. A new English word needs its translation in every language file in the same change:
`tests/python/hyrule_progress/core/test_translations.py` fails on a missing word, a lost `{placeholder}` or changed
markup. `USes` and `USfr` hold only the words that differ from `EUes` and `EUfr`.

## Benchmarks

`hyrule_bench` (`src/python/hyrule_bench/`) measures setup, startup, the page, requests under load, reading a new save and memory, on your own
game files, against BotW and TotK Progress Map or an earlier Hyrule Progress: how to run it and the results so far
are in [benchmarks.md](benchmarks.md).

## Releases

Releases are made by [semantic-release](https://github.com/semantic-release/semantic-release) from the commit
messages, so write them as [Conventional Commits](https://www.conventionalcommits.org/):

| Commit | Release |
|---|---|
| `feat: …` | minor version |
| `fix: …`, `perf: …` | patch |
| `feat!: …` or a `BREAKING CHANGE:` footer | minor while the version is 0.x, major from 1.0.0 |
| `docs:`, `style:`, `refactor:`, `test:`, `build:`, `ci:`, `chore:` | none |

Every commit since the last release is in its notes and in `CHANGELOG.md`, under a heading for its type (Features,
Bug Fixes, Documentation, Build System...), so the commits that make no release of their own still show in the next
one. A `#12` in a message links to this repository's issue 12; name an issue elsewhere (such as in the original BotW
or TotK Progress Map) by its full URL.

On every push to `main`, `.github/workflows/release.yml` works out the next version, builds the apps with it
(`hyrule_release/set_version.py` writes it into `src/python/hyrule_progress/core/paths.py`, `pyproject.toml` and `uv.lock`), then
semantic-release:

- adds the release's changes to [`CHANGELOG.md`](../CHANGELOG.md), writes the version into `pyproject.toml`,
  `uv.lock` and `src/python/hyrule_progress/core/paths.py` (`hyrule_release/set_version.py`), and commits them to `main` as
  `chore(release): <version> [skip ci]`;
- tags that commit with the plain version (`0.1.0`, no `v`) and publishes the GitHub release with the files;
- appends the downloads and documentation links from `hyrule_release/release_notes.py` to the release page.

Hyrule Progress counts from 0.0.0: the tag `0.0.0` on the repository's first commit marks where it starts (without
it, semantic-release would make the first release 1.0.0). semantic-release goes on from the highest version tag on
`main` and reads `v1.0.0` as 1.0.0 too, so the original projects' `v<version>` tags must never be pushed here. While
the version is 0.x a breaking change makes a minor release (the `releaseRules` in `.releaserc.json`); to go to 1.0.0,
remove that rule and make the next release a breaking one.

Don't tag by hand (apart from that `0.0.0`), and don't edit `CHANGELOG.md` or the version in `pyproject.toml`, `uv.lock` or `paths.py`: the
release commit keeps them at the latest release, which is also what running from source shows. After a release,
`git pull --rebase` before pushing again: `main` has the release commit.

semantic-release and its plugins are pinned in `package.json` and `bun.lock` (commit both) and run with
[bun](https://bun.sh), the version in `package.json`'s `packageManager`; settings in `.releaserc.json`. To try a
release locally (needs a `GITHUB_TOKEN` for the GitHub checks):

```
bun install --frozen-lockfile
bun --bun run release --dry-run --no-ci
```

`bun --bun` runs semantic-release on bun itself, which reports itself to it as Node.js 26.3. semantic-release 26 and
its newest plugins ask for Node.js 26.13 or newer, so they stay at semantic-release 25 and the plugin versions that
go with it until bun reports a newer Node.js. That includes `conventional-changelog-conventionalcommits` 9: version
10 needs the changelog writer of release-notes-generator 15, and with 14 the release notes fail to render.
