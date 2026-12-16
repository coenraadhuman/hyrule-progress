# Benchmarks

How fast Hyrule Progress sets up, starts and serves the map, measured against the two apps it was made from (BotW
Progress Map and TotK Progress Map) on the same machine, game files and saves. The tool is in `tools/bench/`; the
results of each run are kept in `docs/benchmarks/`.

## 16-12-2026: FastAPI and Granian

Hyrule Progress now serves its routes with FastAPI and the map tiles with Granian, the Rust web server, embedded in
the app (`hyrule-granian`). The same run measured it before the move (`hyrule-http.server`, the baseline's code,
`57e09dc`) and the two originals, on the same machine, game files and saves as the baseline. Setup was not measured
again: the server takes no part in it. Results:
[`2026-12-16-fastapi-granian.json`](benchmarks/2026-12-16-fastapi-granian.json).

| | botw-progress | hyrule-http.server:botw | hyrule-granian:botw | totk-progress | hyrule-http.server:totk | hyrule-granian:totk |
|---|---|---|---|---|---|---|
| Start until it answers (ms) | 346 | 407 | 1171 | 384 | 398 | 1181 |
| Start until the latest save is read (ms) | 875 | 939 | 1719 | 551 | 542 | 1338 |
| Page: open until loaded (ms) | 2116 | 2101 | 1911 | 1983 | 2005 | 1864 |
| Page: zoom in and pan until the tiles are in (ms) | 480 | 456 | 439 | 744 | 308 | 293 |
| Page: reload with a warm cache (ms) | 2059 | 2006 | 1974 | 2069 | 1869 | 1729 |
| Page: requests, KB | 158, 1137 | 159, 1127 | 159, 1232 | 169, 1378 | 171, 1357 | 171, 1468 |
| tiles, one at a time | 418/s, p50 2.16 ms, p99 6.15 ms | 366/s, p50 2.52 ms, p99 5.6 ms | 2914/s, p50 0.32 ms, p99 0.66 ms | 385/s, p50 2.51 ms, p99 4.03 ms | 356/s, p50 2.63 ms, p99 4.25 ms | 3032/s, p50 0.29 ms, p99 0.7 ms |
| tiles, 16 at once | 569/s, p50 11.65 ms, p99 1027.44 ms | 494/s, p50 13.45 ms, p99 1037.43 ms | 4453/s, p50 3.35 ms, p99 9.1 ms | 542/s, p50 11.93 ms, p99 1033.37 ms | 483/s, p50 13.71 ms, p99 1034.24 ms | 4566/s, p50 3.22 ms, p99 8.96 ms |
| /api/progress, one at a time | 354/s, p50 2.58 ms, p99 5.34 ms | 261/s, p50 3.5 ms, p99 7.23 ms | 285/s, p50 3.49 ms, p99 4.17 ms | 329/s, p50 2.9 ms, p99 4.56 ms | 305/s, p50 3.09 ms, p99 4.91 ms | 317/s, p50 3.12 ms, p99 3.84 ms |
| /api/progress, 16 at once | 454/s, p50 14.1 ms, p99 1038.91 ms | 319/s, p50 22.67 ms, p99 1050.08 ms | 349/s, p50 44.56 ms, p99 75.22 ms | 410/s, p50 15.65 ms, p99 1042.05 ms | 365/s, p50 19.35 ms, p99 1055.4 ms | 409/s, p50 37.97 ms, p99 61.6 ms |
| /api/slots, one at a time | 190/s, p50 4.41 ms, p99 9.74 ms | 184/s, p50 4.91 ms, p99 9.73 ms | 349/s, p50 2.87 ms, p99 3.47 ms | 19/s, p50 51.5 ms, p99 66.73 ms | 372/s, p50 2.6 ms, p99 3.78 ms | 446/s, p50 2.27 ms, p99 2.84 ms |
| /api/slots, 16 at once | 217/s, p50 43.02 ms, p99 1097.02 ms | 221/s, p50 42.38 ms, p99 1092.78 ms | 459/s, p50 33.37 ms, p99 69.95 ms | 17/s, p50 810.83 ms, p99 2984.99 ms | 416/s, p50 18.97 ms, p99 1044.89 ms | 663/s, p50 23.7 ms, p99 43.07 ms |
| /api/setup, one at a time | 369/s, p50 2.46 ms, p99 5.38 ms | 340/s, p50 2.73 ms, p99 5.91 ms | 228/s, p50 4.79 ms, p99 5.69 ms | 113/s, p50 8.84 ms, p99 11.84 ms | 105/s, p50 8.94 ms, p99 14.19 ms | 128/s, p50 7.93 ms, p99 10.71 ms |
| /api/setup, 16 at once | 442/s, p50 15.67 ms, p99 1038.18 ms | 429/s, p50 16.29 ms, p99 1037.24 ms | 388/s, p50 39.64 ms, p99 78.54 ms | 171/s, p50 44.04 ms, p99 1116.77 ms | 127/s, p50 63.68 ms, p99 1299.08 ms | 92/s, p50 171.27 ms, p99 329.2 ms |
| page (/), one at a time | 518/s, p50 1.8 ms, p99 3.94 ms | 507/s, p50 1.84 ms, p99 4.12 ms | 475/s, p50 2.06 ms, p99 2.8 ms | 530/s, p50 1.83 ms, p99 2.67 ms | 535/s, p50 1.8 ms, p99 2.65 ms | 445/s, p50 2.22 ms, p99 2.81 ms |
| page (/), 16 at once | 652/s, p50 9.99 ms, p99 1018.93 ms | 654/s, p50 10.21 ms, p99 1022.72 ms | 666/s, p50 23.27 ms, p99 42.29 ms | 639/s, p50 9.9 ms, p99 1023.47 ms | 643/s, p50 9.95 ms, p99 1027.73 ms | 648/s, p50 24.01 ms, p99 41.79 ms |
| app.js, one at a time | 435/s, p50 2.11 ms, p99 5.4 ms | 419/s, p50 2.19 ms, p99 4.68 ms | 379/s, p50 2.62 ms, p99 3.29 ms | 481/s, p50 1.98 ms, p99 3.43 ms | 426/s, p50 2.33 ms, p99 3.09 ms | 364/s, p50 2.74 ms, p99 3.31 ms |
| app.js, 16 at once | 608/s, p50 10.92 ms, p99 1026.51 ms | 573/s, p50 11.81 ms, p99 1031.23 ms | 546/s, p50 28.66 ms, p99 50.28 ms | 592/s, p50 10.91 ms, p99 1028.7 ms | 562/s, p50 11.88 ms, p99 1027.27 ms | 520/s, p50 29.43 ms, p99 57.31 ms |
| New save: read and matched (ms) | 68 | 74 | 69 | 72 | 71 | 71 |
| Progress from the cache (ms) | 3.41 | 4.0 | 7.43 | 3.55 | 4.45 | 4.87 |
| Memory idle / after the page / under load (MB) | 55.4 / 57.8 / 59.1 | 57.4 / 59.9 / 61.0 | 94.4 / 99.5 / 106.9 | 51.4 / 52.7 / 103.1 | 51.5 / 54.0 / 56.0 | 88.1 / 93.2 / 102.5 |

- **The second's wait under load is gone.** 16 requests at once came back within 40 to 80 ms at the 99th
  percentile instead of about a second, on every route (TotK's `/api/setup`, the slowest route, within 330 ms).
  Granian keeps connections open (HTTP/1.1) and queues 128 of them, where `http.server` queued 5.
- **Granian serves the map tiles itself, without Python:** eight times as many one at a time (366 → 2,914 a
  second for BotW), nine times as many 16 at once (494 → 4,453), and the 99th percentile from 1,037 to 9 ms.
- **The routes take as long as before one at a time:** `/api/progress` 3.5 ms in both. The slot list is faster
  (BotW 4.9 → 2.9 ms), as what it answered is now kept while no save changes; the page's own files are 0.2 to
  0.4 ms slower.
- **The page opens 0.1 to 0.2 seconds sooner** (BotW 2,101 → 1,911 ms, TotK 2,005 → 1,864 ms). Moving the map
  takes as long as before: the browser's own drawing is most of it.
- **What it costs:** starting takes 1.2 seconds instead of 0.4 (importing FastAPI and Pydantic takes about 0.6
  seconds on this machine), and the app uses about 37 MB more memory (BotW idle 57 → 94 MB).
- BotW's "progress from the cache" took 7.4 ms against 4.0 before (TotK 4.9 against 4.5), while the same request
  one at a time under oha took 3.5 ms in both. It opens a new connection for each request; this is still to be
  explained.

## 15-12-2026: before the move to FastAPI and Granian

The baseline for the server move: all three apps still serve with Python's `http.server`. The originals are the
`botw-progress` and `totk-progress` folders the app was made from (BotW Progress Map 1.0.0, TotK Progress Map
1.10.0); Hyrule Progress is commit `57e09dc`. Game files: BotW from Savage Wind, TotK 1.4.3 from TotK Recomp; one
save each. Machine: AMD GX-420GI (4 cores), 7 GB, Linux; Python 3.14. Results:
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
