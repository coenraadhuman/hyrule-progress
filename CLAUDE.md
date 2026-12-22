# CLAUDE.md

## Rule: all game data is extracted from the user's own game files

Positions, names, text, save flag names and hashes, icons, map tiles and photos are all read from the user's game
files at setup (`build_mapdata.py`, `build_quests.py`, `build_outfits.py`, `build_icons.py`, `maptiles.py`, in each
game's `src/python/hyrule_progress/games/<id>/`) into `assets/`, which is never committed. Nothing derived from the game
goes in the repository, not even small tables. The one exception is the screenshots in `docs/screenshots/` (see
Screenshots): pictures of the app for the docs, never data the app reads.

- Never hard-code game data (positions, place or item names, flag names, CRC32 hashes) in Python, the page
  (`src/web/core/`), a game's `src/web/games/<id>/game.ts`, JSON or anywhere. Find where the game keeps it (placed
  actors, `Static.smubin`, `Location.smubin`, `gamedata.ssarc`, message files...) and extract it in the `build_*.py`
  step, so it comes out in the user's language. Tears of the Kingdom came over with some such tables: `docs/totk.md`
  lists them, to be rebuilt from the game files.
- Taking a feature from a fork that hard-codes such data (e.g. Hyrule Compass's chest and shrine hints, Hinox
  necklaces, Stables, Goddess Statues and cooking pots in their `app.js`): take the idea, rebuild the data from
  the game files; their comments usually say how it was found.
- Allowed in source: how to find things (actor name patterns, parameter names, paths in the game files) and the
  app's own words (`src/web/core/i18n/`, short hints written for this app).
- Changing what the build writes: bump the game's `DATA_VERSION` (`games/<id>/game.py`: map data, quests,
  outfits), `TILES_VERSION` (`games/<id>/maptiles.py`, tiles) or the icon set's `VERSION` (`build_icons.py`) so
  existing installs rebuild. A change to a shared reader in `core/` bumps every game it changes the output of.
- Test against real game files in a scratch folder; never commit what is built from them (`assets/`, extracted
  files, test output).

## Python

- Packages with [uv](https://docs.astral.sh/uv/): `pyproject.toml` + `uv.lock` (commit both), `uv add` / `uv remove`
  to change them, `uv run` to run anything (`uv run hyrule-progress`, `uv run --group build pyinstaller`). No pip, no
  requirements files.
- Code passes `uv run ruff check`, `uv run ruff format --check`, `uv run ty check` and `uv run pytest` (config in
  `pyproject.toml`, run by `.github/workflows/check.yml`). Fix what they report rather than silencing it; a `noqa`
  or `ty: ignore` says why.
- Python 3.14 (`.python-version`, `requires-python`, Ruff's `target-version`); don't raise it without the owner's
  approval.

## Code habits (habit-hooks)

- Run `uv run habit-hooks` before calling any work done (it needs `bun install` once, for jscpd), and treat what it
  reports as work to do: it fails on new structural smells (long or complex functions, too many parameters, deep
  nesting, oversized files, unused code). Its coaching says how to fix each; fix the shape, not the number.
- Apply its coaching only to the lines your change writes or changes. Code moved unchanged to another file (a split,
  a rename) keeps its smells as they were: leave them for a change that works on that code, and say in your report
  which findings are on moved lines.
- The smells already in the code when it was added are snoozed in `.habit-hooks/snooze.json`. Never snooze a finding,
  or change `.habit-hooks/config.toml` to quiet one, without the owner's explicit approval. When you refactor a
  snoozed file, fix its smells and prune the snooze (`docs/development.md`).

## Bun tooling

- semantic-release, jscpd (for habit-hooks) and the page's build, types and tests run with [bun](https://bun.sh), not
  Node.js or npm: `package.json` + `bun.lock` (commit both), `bun add -d` to change them, `bun --bun run release` to run
  semantic-release (`docs/development.md`). `node_modules/` is never committed.
- The page's source is `src/web/` (`core/`, and each game's part in `games/<id>/`). `bun run build:web`
  (`src/web/build.ts`) builds it into `src/python/hyrule_progress/core/web/`, where the app serves it from, which is
  never committed. The page is TypeScript (`tsconfig.json`; `bun run typecheck` runs tsc): Preact components and
  signals, the map [OpenLayers](https://openlayers.org/), imported where it is used (`src/web/core/map/`).

## Testing

- New features get a test (written first), docs and a screenshot. Small fixes only need the checks to pass and the
  fix seen working.
- A feature's Python logic gets a pytest test in `tests/python/<package>/`, beside its module's place (`tests/python/hyrule_progress/core/test_saves.py` for `core/saves.py`), written first: watch it fail, then make it pass. Keep
  the logic in plain functions in its own module (like `usermarkers.py`) and the route in `core/api/` a thin
  call to it, so a test reaches every decision without a server.
- Tests use made-up data in `tmp_path`: never game files, real saves or anything built from them, no network, no
  real clock. A new module is fully covered (`uv run pytest --cov`).
- A change to the page gets a `bun test` test beside its module (`panel/Quests.test.tsx` for `panel/Quests.tsx`),
  written first, with the made-up game and server answers in `src/web/test/`; the types pass `bun run typecheck`.
  Scripts that drive the page (`hyrule_screenshots`, `hyrule_bench`) go through `window.hyrule` (`core/testing.ts`).
- Check every change to the page in a real browser too. Run the app from a scratch copy of the repository whose data
  folder holds data built from your own game files (never the repository folder itself), with `--port` and `--save-dir`.
  A headless browser (Playwright) can drive it: do what a player would (click, right-click, fill in, reload) and check
  the result and that the console shows no errors. Also check what the change touches: stacked-marker lists,
  spoiler-free mode, search, the target, and the phone view (read-only, and with *Other devices can add and edit my
  markers* on). Other devices may only ever change the markers (`post_allowed` in `core/api/guard.py`): never open
  another request to them.
- A change to the page's layout or controls: run `hyrule_devices` against the scratch copy too (phones and tablets
  upright and sideways, `docs/development.md`).
- Changes to the build (`hyrule-progress.spec`, `hyrule_release/appimage.py`, the release workflow): build locally with the
  spec and start what it made (`--no-browser --port <n>`, then `/api/ping`); the release workflow smoke-tests every
  system the same way.
- Done means the checks pass (Ruff, ty, pytest, tsc, bun test, habit-hooks) and the change is seen working.

## Commits

- [Conventional Commits](https://www.conventionalcommits.org/): semantic-release makes the version and the changelog
  from them (`docs/development.md`). `feat:` is a minor release, `fix:` and `perf:` a patch, `!` after the type or
  a `BREAKING CHANGE:` footer a major one (a minor one while the version is 0.x); `docs:`, `style:`, `refactor:`,
  `test:`, `build:`, `ci:` and `chore:` make no release.
- The subject says what changes for the player in plain words (`feat: your own map markers`), lower case, no full
  stop; the body says why and anything a reviewer needs. Name an issue of one of the original projects (BotW or
  TotK Progress Map) in the body by its full URL (`https://github.com/phatnguyen-v1/botw-progress/issues/11`): the changelog links every `#11` to this repository's
  own issue 11, even written as `owner/repo#11`.
- One change per commit: a feature with its tests, docs and screenshot together; formatting-only changes in their own
  `style:` commit; moves (`git mv`) apart from edits, so history follows the files.

## Docs

- `README.md` stays short (what it is, features in a line each, get started, links, thanks); the detail goes in
  `docs/` (`features/`, `how-it-works.md`, `development.md`, `forks.md`).
- `CHANGELOG.md` is written by semantic-release from the commit messages: never edit it by hand.
- The version (`pyproject.toml`, `uv.lock`, `src/python/hyrule_progress/core/paths.py`) is written by the release commit with the
  changelog (`hyrule_release/set_version.py`): never change it by hand.
- Every new feature a player sees is documented in the same change: a line in the README's feature list, its
  own page in `docs/features/` (`<feature>.md`) saying what it does and how to use it, with a screenshot; the README
  line's title links to that page, and `docs/features/README.md` lists it.

## Screenshots

- Each feature's page in `docs/features/` shows it in a screenshot: `docs/screenshots/<feature>.webp`, 1400 x 860 (a
  1400 x 860 browser viewport), WebP at quality 80 (about 100-200 KB), with alt text saying what it shows.
- Take it from the running app as for testing (a scratch copy with data built from your own game files and a real
  save), in a headless browser at 1400 x 860, by `hyrule_screenshots`, so it can be taken again: the save slot,
  *Missing*, the legend's default layers (not *Show all*), spoiler-free off and no target unless the shot is about
  them. Show the feature in use, at a zoom where it reads well, its popup or form open, with nothing covering it. A
  new shot is a new step in that script.
- What you type into a shot (marker titles, notes) is made up. Nothing personal: no folder paths, user names or save
  details beyond the slot and play time (Settings and setup show paths: leave them out of shots).
- When a change alters what an existing screenshot shows, take that one again too.

