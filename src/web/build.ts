// Builds the page from src/web into the Python package, where the app serves it from (core/web: generated, not
// committed; the release build runs this before PyInstaller packs it, and a run from source on start):
//
//     bun run build:web
//
// The page (core/main.tsx, with Preact and OpenLayers) is bundled into core/web/app.js and app.css; each game's part
// (games/<id>/game.ts) into core/web/games/<id>/game.js, beside its icons and words; the mask worker into mask-worker.js.
import { cp, mkdir, readdir, rm } from 'node:fs/promises';
import { join } from 'node:path';

const SOURCE = import.meta.dir;
const OUT = join(SOURCE, '..', 'python', 'hyrule_progress', 'core', 'web');
const CORE_FILES = ['index.html', 'app-icon.png', 'i18n', 'icons']; // copied as they are
const GAME_SCRIPT = 'game.ts';

async function bundle(entry: string, outdir: string, name: string): Promise<void> {
  const result = await Bun.build({
    entrypoints: [entry], outdir, format: 'iife', target: 'browser', minify: true, naming: { entry: `${name}.[ext]`, asset: '[name].[ext]' },
  });
  if (!result.success) throw new AggregateError(result.logs, `${entry} did not build`);
}

async function copyInto(from: string, to: string, names: string[]): Promise<void> {
  await mkdir(to, { recursive: true });
  await Promise.all(names.map((name) => cp(join(from, name), join(to, name), { recursive: true })));
}

async function buildGames(): Promise<void> {
  const games = join(SOURCE, 'games');
  for (const id of await readdir(games)) {
    const from = join(games, id);
    const to = join(OUT, 'games', id);
    await bundle(join(from, GAME_SCRIPT), to, 'game');
    await copyInto(from, to, (await readdir(from)).filter((name) => name !== GAME_SCRIPT));
  }
}

await rm(OUT, { recursive: true, force: true });
await copyInto(join(SOURCE, 'core'), OUT, CORE_FILES);
await bundle(join(SOURCE, 'core', 'main.tsx'), OUT, 'app');
await bundle(join(SOURCE, 'core', 'map', 'maskworker.ts'), OUT, 'mask-worker');
await buildGames();
console.log(`built ${OUT}`);
