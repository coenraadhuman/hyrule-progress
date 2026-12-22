import { afterEach, beforeEach, expect, test } from 'bun:test';
import TileLayer from 'ol/layer/Tile.js';
import { revealable, uncovered } from '../reveal.ts';
import { data, progress, reveal } from '../state.ts';
import type { MapData } from '../types.ts';
import { clipToTowers } from './reveal.ts';

const tower = (internal_name: string) => ({ internal_name, position: { x: 0, y: 0, z: 0 } });
const save = (done: number[], mtime = 1) => ({ slot: 1, mtime, playtime: 1, done: { beacon: done } });

beforeEach(() => {
  data.value = { beacons: [tower('Tower01'), tower('Tower02')] } as unknown as MapData;
  progress.value = save([1, 0]);
  reveal.value = true;
  revealable.value = { surface: ['Tower01', 'Tower02'] };
});
// the setting is the page's own: other test files start without it
afterEach(() => {
  revealable.value = {};
  uncovered.value = {};
});

const settled = () => new Promise((done) => setTimeout(done, 20));
async function laidTimes(): Promise<() => number> {
  const tiles = new TileLayer();
  let laid = 0;
  tiles.on('change', () => laid++);
  clipToTowers(tiles, { layer: 'surface', area: [0, -1, 1, 0], url: (t) => `/masks/${t}.png` });
  await settled();
  return () => laid;
}

test('a new save with the same towers opened leaves the masks laid as they are', async () => {
  const laid = await laidTimes();
  const before = laid();

  progress.value = save([1, 0], 2);
  await settled();

  expect(laid()).toBe(before);
});

test('a tower opened since lays the masks again', async () => {
  const laid = await laidTimes();
  const before = laid();

  progress.value = save([1, 1], 2);
  await settled();

  expect(laid()).toBe(before + 1);
});
