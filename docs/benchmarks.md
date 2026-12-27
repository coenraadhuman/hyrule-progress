# Benchmarks

How fast Hyrule Progress starts and serves the map, against the two apps it was made from, on the same machine,
game files and saves. Each run is a file in [`benchmarks/`](benchmarks/): the numbers, the versions measured and
what they show (`about`). `uv run --group tools python -m hyrule_bench report <file>` prints them as tables.

## Latest: 1.20.0 on a faster machine (27-12-2026)

Hyrule Progress 1.20.0 against the two originals on a Ryzen 9 3900X (24 threads, 30 GB, Intel Arc B580), the page
on the graphics card. The numbers are far below the earlier runs' because the machine is faster: compare within
this table only.

| | BotW Progress Map | Hyrule (BotW) | TotK Progress Map | Hyrule (TotK) |
|---|---|---|---|---|
| Setup | 43.0 s | 33.8 s | 35.5 s | 39.8 s |
| Start until it answers | 139 ms | 135 ms | 150 ms | 144 ms |
| Page open until loaded | 332 ms | 680 ms | 810 ms | 974 ms |
| Zoom in and pan until the tiles are in | 74 ms | 38 ms | 221 ms | 42 ms |
| Zoom, every marker shown, CPU slowed 4 times (frames a second) | 50 | 60 | 57 | 60 |
| Map tiles, 16 at once | 1,275/s | 16,290/s | 2,263/s | 12,964/s |
| Saves list, 16 at once, p99 | 219 ms | 13 ms | 1,660 ms | 5 ms |
| A new save read and matched | 32 ms | 20 ms | 24 ms | 10 ms |
| Memory, idle | 54 MB | 64 MB | 51 MB | 58 MB |

It serves much faster and moves the map sooner, but opens the page later: it asks for about twice as many files
(297 against 158 for BotW), mostly game icons and its own code. After a rebuild it is back near idle (58 to 59
MB); the build's own processes peak at 2.7 GB for BotW (a worker for each of the 24 threads, most likely) and 294
MB for TotK. The run file says what not to rely on.

## OpenLayers (16-12-2026)

Hyrule Progress after the move to OpenLayers and a WebSocket, against the two originals, the page on the graphics card:

| | BotW Progress Map | Hyrule (BotW) | TotK Progress Map | Hyrule (TotK) |
|---|---|---|---|---|
| Zoom, every marker shown (frames a second) | 50 | 60 | 54 | 60 |
| Same, CPU slowed 4 times | 23 | 49 | 40 | 54 |
| Zoom in and pan until the tiles are in | 373 ms | 197 ms | 555 ms | 201 ms |
| Page open until loaded | 2.4 s | 2.5 s | 2.8 s | 2.4 s |
| Map tiles, 16 at once, p99 | 1,034 ms | 7 ms | 1,032 ms | 9 ms |
| Start until it answers | 0.35 s | 1.2 s | 0.38 s | 1.2 s |
| Memory, idle | 55 MB | 91 MB | 52 MB | 82 MB |

## Nuitka, tried and not taken (20-12-2026)

The app built by [Nuitka](https://nuitka.net/) against the same code built by PyInstaller, as a one file (the
AppImage's numbers, in the run file, are alike but for memory: 132 against 95 MB idle):

| | PyInstaller (BotW) | Nuitka (BotW) | PyInstaller (TotK) | Nuitka (TotK) |
|---|---|---|---|---|
| Start until it answers | 2.8 s | 2.5 s | 2.8 s | 2.4 s |
| Page open until loaded | 3.2 s | 2.9 s | 3.4 s | 3.1 s |
| Setup | 319 s | 279 s | 377 s | 378 s |
| The page, 16 at once | 603/s | 457/s | 544/s | 463/s |
| Map tiles, 16 at once | 4,452/s | 4,209/s | 4,666/s | 4,599/s |
| Memory, idle | 100 MB | 176 MB | 94 MB | 170 MB |

It starts and sets up sooner, serves many requests at once more slowly (every one still within 100 ms), and takes
more memory, mostly its compiled code (the app's own memory is the same). Building takes 42 minutes on this machine
instead of 1.4 (9 with ccache), and the AppImage is 10 MB bigger. Not worth the switch: the app stays on
PyInstaller. Building with Nuitka needs `multiprocessing.spawn.freeze_support()` (it sets no `sys.frozen`), a
`__name__` guard in `__main__.py` (a worker imports it again) and Tk's plugin; the run file says more.

## Runs

- [`2026-12-27-erebor.json`](benchmarks/2026-12-27-erebor.json): 1.20.0 with both originals on a Ryzen 9 3900X
  and an Intel Arc B580: setup, serving, the page and memory around a rebuild.
- [`2026-12-20-nuitka.json`](benchmarks/2026-12-20-nuitka.json): a Nuitka build against the PyInstaller build, one
  file and AppImage, with setup times, build times and sizes; not taken.
- [`2026-12-16-openlayers.json`](benchmarks/2026-12-16-openlayers.json): after the move to OpenLayers and the
  WebSocket, with both originals; the page on the graphics card, with frame rates.
- [`2026-12-16-fastapi-granian.json`](benchmarks/2026-12-16-fastapi-granian.json): after the move, with Hyrule
  Progress before it and both originals.
- [`2026-12-15-before-fastapi.json`](benchmarks/2026-12-15-before-fastapi.json): the baseline, with setup times.

Machine, up to 20-12-2026: AMD GX-420GI (4 cores, Radeon R7E graphics), 7 GB, Linux, Python 3.14. Each run file
names its machine.

## Running it

On your own game files and saves, in a folder outside the repository (nothing built from the game files is
committed):

1. Copy each app into `apps/`, give it its packages and set it up once. Copy the saves: the benchmark changes their
   modification time.
2. Download [oha](https://github.com/hatoo/oha/releases), and Leaflet's `leaflet.min.js` and `leaflet.min.css` into
   the `cdn` folder. Get Chromium with `uv run --group tools playwright install chromium`.
3. Write the config: [`src/python/hyrule_bench/config.example.json`](../src/python/hyrule_bench/config.example.json) lists every field.
4. From the repository, with nothing else running:

   ```
   uv run --group tools python -m hyrule_bench setup   ../bench/config.json before botw-progress totk-progress
   uv run --group tools python -m hyrule_bench serving ../bench/config.json before botw-progress totk-progress
   uv run --group tools python -m hyrule_bench report  ../bench/results/before.json
   ```

   `rebuild` (Hyrule Progress only) measures memory around a rebuild of a set-up app: idle, at the peak with the
   build's own processes, and what is left once it has ended. The app builds in a process of its own, so after a
   rebuild it should be back where it was idle, which is what matters on a Steam Deck, where it runs beside the game.

It measures setup, startup (median of five), the page in headless Chromium on the graphics card (open, zoom and pan,
warm reload, and frames a second while dragging and zooming with every marker shown, also with the CPU slowed down
four times), requests with oha (one at a time and 16 at once, on the page, `app.js`, three API routes and every map
tile), reading a new save, and memory.
