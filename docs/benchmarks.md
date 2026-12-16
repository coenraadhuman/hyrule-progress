# Benchmarks

How fast Hyrule Progress starts and serves the map, against the two apps it was made from, on the same machine,
game files and saves. Each run is a file in [`benchmarks/`](benchmarks/): the numbers, the versions measured and
what they show (`about`). `uv run --group tools python -m hyrule_bench report <file>` prints them as tables.

## Latest: OpenLayers (16-12-2026)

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

## Runs

- [`2026-12-16-openlayers.json`](benchmarks/2026-12-16-openlayers.json): after the move to OpenLayers and the
  WebSocket, with both originals; the page on the graphics card, with frame rates.
- [`2026-12-16-fastapi-granian.json`](benchmarks/2026-12-16-fastapi-granian.json): after the move, with Hyrule
  Progress before it and both originals.
- [`2026-12-15-before-fastapi.json`](benchmarks/2026-12-15-before-fastapi.json): the baseline, with setup times.

Machine: AMD GX-420GI (4 cores, Radeon R7E graphics), 7 GB, Linux, Python 3.14.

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

It measures setup, startup (median of five), the page in headless Chromium on the graphics card (open, zoom and pan,
warm reload, and frames a second while dragging and zooming with every marker shown, also with the CPU slowed down
four times), requests with oha (one at a time and 16 at once, on the page, `app.js`, three API routes and every map
tile), reading a new save, and memory.
