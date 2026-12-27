import { afterEach, beforeEach, expect, test } from 'bun:test';
import TileLayer from 'ol/layer/Tile.js';
import type TileImage from 'ol/source/TileImage.js';
import { fakeApi } from '../../test/fake-api.ts';
import { MAP_AREA } from '../coords.ts';
import { revealable, type Uncovered, uncovered } from '../reveal.ts';
import { layer, progress, reveal } from '../state.ts';
import { setupTiles, showLayer } from './tiles.ts';
import { map, PROJ, view } from './view.ts';

beforeEach(() => {
  progress.value = null; // no save: nothing lays masks over the ones a test lays
});
afterEach(() => {
  uncovered.value = {};
});

const WITH_FINEST = { lods: ['02', '01', '00'], pieces: { '00': 4 }, built: 1 };

test('zoomed in as far as the map goes, the tiles still show', async () => {
  fakeApi({ '/assets/fake/tiles/meta.json': [200, WITH_FINEST] });
  await setupTiles();
  showLayer();

  view().setResolution(view().getMinResolution());

  const shown = map.getLayers().getArray().filter((l) => l instanceof TileLayer && l.isVisible(view()));
  expect(shown).toHaveLength(1);
});

const shownLayers = () => map.getLayers().getArray().filter((l) => l instanceof TileLayer && l.getVisible());

const REVEALED = { ...WITH_FINEST, reveal: { surface: ['Tower01'] } };
const url = (l: unknown) => ((l as TileLayer).getSource() as TileImage).getTileUrlFunction()([0, 0, 0], 1, PROJ);
const laid = (alpha: number) => ({ alpha: new Uint8ClampedArray(120).fill(alpha), width: 12, height: 10, extent: MAP_AREA });
const EDGE = { ...laid(0), alpha: Uint8ClampedArray.from({ length: 120 }, (_, i) => (i % 12 ? 0 : 255)) }; // the first column
async function revealedMap(on: boolean, area: Uncovered | null = EDGE): Promise<string[]> {
  fakeApi({ '/assets/fake/tiles/meta.json': [200, REVEALED] });
  uncovered.value = area ? { surface: area } : {};
  layer.value = 'surface';
  reveal.value = on;
  await setupTiles();
  showLayer();
  return shownLayers().map((l) => url(l)?.split('?')[0] ?? '');
}

test('with the towers drawn at setup, the blueprint lies under the map the towers uncover', async () => {
  const shown = await revealedMap(true);

  expect(revealable.value).toEqual({ surface: ['Tower01'] });
  expect(shown).toEqual(['/assets/fake/tiles/blueprint/surface/02/0-0.webp', '/assets/fake/tiles/surface/02/0-0.webp']);
});

test('where the towers uncover all of a tile its blueprint is left out, and where they uncover none the map', async () => {
  const blueprint = '/assets/fake/tiles/blueprint/surface/02/0-0.webp';
  const map = '/assets/fake/tiles/surface/02/0-0.webp';
  expect(await revealedMap(true, laid(255))).toEqual(['', map]);
  expect(await revealedMap(true, laid(0))).toEqual([blueprint, '']);
});

const keys = () => shownLayers().map((l) => (l as TileLayer).getSource()?.getKey());
async function keysAroundLaying(first: Uncovered | null): Promise<[unknown[], unknown[]]> {
  await revealedMap(true, first);
  const before = keys();
  uncovered.value = { surface: laid(255) };
  return [before, keys()];
}

test('a tower opened since asks for the tiles again, so the ones it uncovers load', async () => {
  const [before, after] = await keysAroundLaying(laid(0));

  expect(after.every((k, i) => k !== before[i])).toBe(true);
});

test('the first masks laid over a map that opened without them leave its tiles as they are, none was left out', async () => {
  const [before, after] = await keysAroundLaying(null);

  expect(after).toEqual(before);
});

test('with the reveal off, the whole map shows and no blueprint', async () => {
  expect(await revealedMap(false)).toEqual(['/assets/fake/tiles/surface/02/0-0.webp']);
});

test('the lit layer has no blueprint under it, and its own canvas for the light to cut', async () => {
  fakeApi({ '/assets/fake/tiles/meta.json': [200, REVEALED] });
  layer.value = 'below';
  reveal.value = true;
  uncovered.value = { below: laid(255) };
  await setupTiles();
  showLayer();

  const shown = shownLayers();
  expect(shown.map((l) => url(l)?.split('?')[0])).toEqual(['/assets/fake/tiles/below/02/0-0.webp']);
  expect(shown[0].getClassName()).toBe('ol-layer reveal-below');
});
