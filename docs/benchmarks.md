# Benchmarks

How fast Hyrule Progress sets up, starts and serves the map, measured against the two apps it was made from (BotW
Progress Map and TotK Progress Map) on the same machine, game files and saves. The tool is in `tools/bench/`; the
results of each run are kept in `docs/benchmarks/`.

## 15-12-2026: before the move to FastAPI and Granian

The baseline for the server move: all three apps still serve with Python's `http.server`. The originals are the
`botw-progress` and `totk-progress` folders the app was made from (TotK Progress Map 1.9.1); Hyrule Progress is
commit `57e09dc`. Game files: BotW from Savage Wind, TotK 1.4.3 from TotK Recomp; one save each. Machine: AMD
GX-420GI (4 cores), 7 GB, Linux; Python 3.14. Results:
[`2026-12-15-before-fastapi.json`](benchmarks/2026-12-15-before-fastapi.json).

### Setup from the game files

| | botw-progress | hyrule-progress:botw | totk-progress | hyrule-progress:totk |
|---|---|---|---|---|
| Full setup (s) | 249.8 | 254.7 | 991.1 | 990.1 |
| Tiles (s) | 85.9 | 84.6 | 853.6 | 855.5 |
| Map data (s) | 18.2 | 21.2 | 40.8 | 39.0 |
| Quests (s) | 15.9 | 18.8 | 5.5 | 5.3 |
| Outfits (s) | 129.2 | 129.6 | 89.8 | 88.5 |

Setup takes as long in Hyrule Progress as in the originals. Drawing the map tiles is most of it (TotK: 855 of 990
seconds), then BotW's outfit list (130 seconds): both are work on the game files, not something the server changes.

### Serving

| | botw-progress | hyrule-progress:botw | totk-progress | hyrule-progress:totk |
|---|---|---|---|---|
| Start until it answers (ms) | 368 | 399 | 329 | 387 |
| Start until the latest save is read (ms) | 898 | 922 | 1356 | 544 |
| Page: open until loaded (ms) | 2128 | 2212 | 2066 | 2038 |
| Page: zoom in and pan until the tiles are in (ms) | 460 | 471 | 736 | 315 |
| Page: reload with a warm cache (ms) | 2052 | 2109 | 1980 | 1931 |
| Page: requests, KB | 158, 1214 | 159, 1217 | 169, 1429 | 171, 1482 |
| tiles, one at a time | 387/s, p50 2.5 ms, p99 3.93 ms | 348/s, p50 2.78 ms, p99 4.43 ms | 425/s, p50 2.27 ms, p99 3.55 ms | 372/s, p50 2.46 ms, p99 5.07 ms |
| tiles, 16 at once | 551/s, p50 11.73 ms, p99 1033.23 ms | 481/s, p50 13.55 ms, p99 1030.92 ms | 560/s, p50 11.48 ms, p99 1028.58 ms | 504/s, p50 13.15 ms, p99 1033.44 ms |
| /api/progress, one at a time | 356/s, p50 2.67 ms, p99 4.3 ms | 267/s, p50 3.47 ms, p99 5.56 ms | 333/s, p50 2.92 ms, p99 4.6 ms | 304/s, p50 3.04 ms, p99 6.26 ms |
| /api/progress, 16 at once | 446/s, p50 14.2 ms, p99 1039.28 ms | 313/s, p50 22.95 ms, p99 1056.86 ms | 405/s, p50 15.52 ms, p99 1042.76 ms | 383/s, p50 18.46 ms, p99 1045.75 ms |
| /api/slots, one at a time | 197/s, p50 4.33 ms, p99 7.45 ms | 203/s, p50 4.3 ms, p99 7.4 ms | 20/s, p50 49.4 ms, p99 71.34 ms | 378/s, p50 2.46 ms, p99 5.25 ms |
| /api/slots, 16 at once | 215/s, p50 41.86 ms, p99 1096.99 ms | 216/s, p50 40.44 ms, p99 1101.53 ms | 17/s, p50 889.87 ms, p99 2531.32 ms | 434/s, p50 17.68 ms, p99 1039.33 ms |
| /api/setup, one at a time | 369/s, p50 2.6 ms, p99 3.87 ms | 359/s, p50 2.68 ms, p99 4.18 ms | 109/s, p50 8.47 ms, p99 11.95 ms | 112/s, p50 7.83 ms, p99 17.41 ms |
| /api/setup, 16 at once | 434/s, p50 15.47 ms, p99 1040.08 ms | 414/s, p50 16.23 ms, p99 1039.99 ms | 170/s, p50 44.18 ms, p99 1104.96 ms | 128/s, p50 63.83 ms, p99 1127.14 ms |
| page (/), one at a time | 540/s, p50 1.81 ms, p99 2.55 ms | 528/s, p50 1.84 ms, p99 2.64 ms | 533/s, p50 1.83 ms, p99 2.61 ms | 493/s, p50 1.88 ms, p99 4.54 ms |
| page (/), 16 at once | 638/s, p50 9.85 ms, p99 1024.17 ms | 640/s, p50 9.9 ms, p99 1024.69 ms | 642/s, p50 9.84 ms, p99 1024.11 ms | 665/s, p50 9.52 ms, p99 1021.0 ms |
| app.js, one at a time | 439/s, p50 2.26 ms, p99 3.08 ms | 432/s, p50 2.26 ms, p99 3.12 ms | 449/s, p50 2.22 ms, p99 3.01 ms | 416/s, p50 2.28 ms, p99 5.24 ms |
| app.js, 16 at once | 587/s, p50 11.01 ms, p99 1026.65 ms | 562/s, p50 11.6 ms, p99 1032.06 ms | 580/s, p50 11.05 ms, p99 1033.22 ms | 585/s, p50 11.61 ms, p99 1029.24 ms |
| New save: read and matched (ms) | 77 | 77 | 86 | 80 |
| Progress from the cache (ms) | 3.69 | 4.09 | 3.84 | 4.01 |
| Memory idle / after the page / under load (MB) | 55.2 / 57.5 / 58.6 | 57.0 / 59.5 / 60.4 | 270.0 / 269.1 / 306.3 | 51.2 / 53.6 / 55.4 |

- **16 requests at once wait a second at the 99th percentile, in every app.** `http.server` speaks HTTP/1.0, so
  every request opens a new connection, and it queues only 5 of them: the rest are dropped and the browser tries
  again a second later. A map move asks for 20 to 50 tiles at once, so this is what a player feels.
- **Opening the page takes about 2.1 seconds until the progress is in**, in every app: the page asks for what it
  needs one after another more than the server is slow.
- Hyrule Progress already reads TotK's slot list 20 times faster (49 → 2.5 ms) and its first save sooner (1,356 →
  544 ms), with a fifth of the memory (306 → 55 MB). Its `/api/progress` for BotW under load is slower than BotW
  Progress Map's (446 → 313 requests a second).

## Running it

On your own game files and saves, in a folder outside the repository (nothing built from the game files is ever
committed): copies of the apps, each set up once, and a config that says where everything is.

1. Copy each app into `apps/` and give it its packages (`uv sync` in BotW Progress Map and Hyrule Progress; a
   `.venv` with `requirements.txt` in TotK Progress Map). Copy the saves, so the benchmark never touches the
   game's own: it gives them a new modification time to measure reading a new save.
2. Download [oha](https://github.com/hatoo/oha/releases) for your system, and Leaflet's `leaflet.min.js` and
   `leaflet.min.css` (the versions in `core/web/index.html`) into the `cdn` folder: the page gets them from there
   instead of the internet.
3. Write the config: [`tools/bench/config.example.json`](../tools/bench/config.example.json) lists every field.
   Relative paths are relative to the config file. `env` is extra environment for the browser (`LD_LIBRARY_PATH`
   when the system lacks Chromium's libraries). Get Chromium with `uv run --group bench playwright install
   chromium`.
4. Run it from the repository:

   ```
   uv run --group bench python tools/bench/bench.py setup   ../bench/config.json before botw-progress totk-progress
   uv run --group bench python tools/bench/bench.py serving ../bench/config.json before botw-progress totk-progress
   uv run --group bench python tools/bench/bench.py report  ../bench/results/before.json
   ```

   `setup` sets each app up from the install (TotK takes about 16 minutes); `serving` needs them set up. Each
   target is added to `<results>/<name>.json` as it finishes. Run nothing else meanwhile: the numbers are only as
   steady as the machine.

What it measures:

- **Setup:** from picking the install until the setup job is done, and when each phase started.
- **Startup:** the median of five starts, until the app answers and until it has read the latest save.
- **The page:** headless Chromium at 1400 x 860 with a cold cache, the median of five runs: until it has loaded
  everything but the requests it repeats on a timer, a zoom to the most detailed tiles and two pans until those
  tiles are in, and a reload with a warm cache.
- **Requests:** [oha](https://github.com/hatoo/oha), five seconds one at a time and ten seconds 16 at once, on the
  page, `app.js`, `/api/progress`, `/api/slots`, `/api/setup` and every map tile in turn.
- **A new save:** the save gets a new modification time and `/api/progress` reads and matches it again (each app
  caches it per modification time); then the same from the cache.
- **Memory:** the resident memory of the app and the processes it started, idle, after the page and at its peak
  under load.
