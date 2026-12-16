// Builds the page from src/web into the Python package, where the app serves it from (core/web: generated, not
// committed; the release build runs this before PyInstaller packs it):
//
//     bun run build:web
//
// core/ goes to core/web/ (the map library, OpenLayers, bundled into vendor/ol.js and ol.css), each game's part to
// core/web/games/<id>/ (its game.js, icons and words), where its Game looks for it.
import { cp, mkdir, readdir, rm } from 'node:fs/promises';
import { join } from 'node:path';

const SOURCE = import.meta.dir;
const OUT = join(SOURCE, '..', 'python', 'hyrule_progress', 'core', 'web');
// Copied as they are; ol_bundle.js is the entry of the map library's bundle instead.
const CORE_FILES = ['index.html', 'app.js', 'style.css', 'app-icon.png', 'i18n', 'icons'];

async function bundleMapLibrary(): Promise<void> {
  const result = await Bun.build({
    entrypoints: [join(SOURCE, 'core', 'ol_bundle.js')],
    outdir: join(OUT, 'vendor'),
    format: 'iife',
    target: 'browser',
    minify: true,
    naming: { entry: 'ol.[ext]', asset: '[name].[ext]' },
  });
  if (!result.success) throw new AggregateError(result.logs, 'the map library did not build');
}

async function copyInto(from: string, to: string, names: string[]): Promise<void> {
  await mkdir(to, { recursive: true });
  await Promise.all(names.map(name => cp(join(from, name), join(to, name), { recursive: true })));
}

async function copyGames(): Promise<void> {
  const games = join(SOURCE, 'games');
  for (const id of await readdir(games)) {
    await copyInto(join(games, id), join(OUT, 'games', id), await readdir(join(games, id)));
  }
}

await rm(OUT, { recursive: true, force: true });
await copyInto(join(SOURCE, 'core'), OUT, CORE_FILES);
await bundleMapLibrary();
await copyGames();
console.log(`built ${OUT}`);
