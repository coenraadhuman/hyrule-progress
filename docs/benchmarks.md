# Benchmarks

How fast Hyrule Progress starts and serves the map, against the two apps it was made from, on the same machine,
game files and saves. Each run is a file in [`benchmarks/`](benchmarks/): the numbers, the versions measured and
what they show (`about`). `uv run --group bench python tools/bench/bench.py report <file>` prints them as tables.

## Latest: FastAPI and Granian (16-12-2026)

Hyrule Progress with BotW, before and after the move from `http.server`:

| | Before | After |
|---|---|---|
| Map tiles, 16 at once | 494/s, p99 1,037 ms | 4,453/s, p99 9 ms |
| Any route, 16 at once, p99 | about 1 s | 40 to 80 ms |
| `/api/progress`, one at a time | 3.5 ms | 3.5 ms |
| Page open until loaded | 2.1 s | 1.9 s |
| Start until it answers | 0.4 s | 1.2 s |
| Memory, idle | 57 MB | 94 MB |

## Runs

- [`2026-12-16-fastapi-granian.json`](benchmarks/2026-12-16-fastapi-granian.json): after the move, with Hyrule
  Progress before it and both originals.
- [`2026-12-15-before-fastapi.json`](benchmarks/2026-12-15-before-fastapi.json): the baseline, with setup times.

Machine: AMD GX-420GI (4 cores), 7 GB, Linux, Python 3.14.

## Running it

On your own game files and saves, in a folder outside the repository (nothing built from the game files is
committed):

1. Copy each app into `apps/`, give it its packages and set it up once. Copy the saves: the benchmark changes their
   modification time.
2. Download [oha](https://github.com/hatoo/oha/releases), and Leaflet's `leaflet.min.js` and `leaflet.min.css` into
   the `cdn` folder. Get Chromium with `uv run --group bench playwright install chromium`.
3. Write the config: [`tools/bench/config.example.json`](../tools/bench/config.example.json) lists every field.
4. From the repository, with nothing else running:

   ```
   uv run --group bench python tools/bench/bench.py setup   ../bench/config.json before botw-progress totk-progress
   uv run --group bench python tools/bench/bench.py serving ../bench/config.json before botw-progress totk-progress
   uv run --group bench python tools/bench/bench.py report  ../bench/results/before.json
   ```

It measures setup, startup (median of five), the page in headless Chromium (open, zoom and pan, warm reload),
requests with oha (one at a time and 16 at once, on the page, `app.js`, three API routes and every map tile), reading
a new save, and memory.
