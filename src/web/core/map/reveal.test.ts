import { afterEach, beforeEach, expect, spyOn, test } from 'bun:test';
import TileLayer from 'ol/layer/Tile.js';
import RenderEvent from 'ol/render/Event.js';
import { litAlpha, MASK } from '../depthsmask.ts';
import { revealable, uncovered } from '../reveal.ts';
import { data, progress, reveal } from '../state.ts';
import type { MapData } from '../types.ts';
import { clipToLight, clipToTowers } from './reveal.ts';
import { map } from './view.ts';
import type { MaskComposer } from './workercomposer.ts';

const tower = (internal_name: string) => ({ internal_name, position: { x: 0, y: 0, z: 0 } });
const save = (done: number[], mtime = 1) => ({ slot: 1, mtime, playtime: 1, done: { beacon: done } });
let asked: string[][] = [];
const composer: MaskComposer = {
  lay: async (urls) => {
    asked.push(urls);
    return { image: null, width: 1, height: 1, alpha: new Uint8ClampedArray(1) };
  },
  light: async (balls) => ({ image: null, width: MASK.width, height: MASK.height, alpha: litAlpha(balls) }),
};

beforeEach(() => {
  asked = [];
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
  clipToTowers(tiles, { layer: 'surface', area: [0, -1, 1, 0], url: (t) => `/masks/${t}.png` }, composer);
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

test("the opened towers' masks are laid", async () => {
  clipToTowers(new TileLayer(), { layer: 'surface', area: [0, -1, 1, 0], url: (t) => `/own/${t}.png` }, composer);
  await settled();

  progress.value = save([1, 1], 2);
  await settled();

  const own = asked.filter((urls) => urls[0].startsWith('/own/'));
  expect(own).toEqual([['/own/Tower01.png'], ['/own/Tower01.png', '/own/Tower02.png']]);
});

const camp = (x: number) => ({ internal_name: `Camp${x}`, position: { x, y: 0, z: 0 } });
function lightData(done: number[], mtime = 1): void {
  data.value = { camps: [camp(0), camp(1000)], lit_spots: [] } as unknown as MapData;
  progress.value = { slot: 1, mtime, playtime: 1, done: { camp: done } };
}
async function lightTimes(): Promise<() => number> {
  const tiles = new TileLayer();
  let laid = 0;
  tiles.on('change', () => laid++);
  clipToLight(tiles, 'below', composer);
  await settled();
  return () => laid;
}

test('the light is laid over the lit layer, and kept so the places in the dark stay off the map', async () => {
  lightData([1, 0]);
  await lightTimes();

  const area = uncovered.value.below;
  expect([area.width, area.height, area.extent]).toEqual([500, 400, [125, -1250, 1375, -250]]);
  const at = (x: number) => area.alpha[200 * area.width + Math.floor((x + 5000) / 20)];
  expect([at(0), at(1000)]).toEqual([255, 0]);
});

async function laidAfter(done: number[]): Promise<number> {
  lightData([1, 0]);
  const laid = await lightTimes();
  const before = laid();
  lightData(done, 2);
  await settled();
  return laid() - before;
}

test('a new save with the same places lit leaves the light as it is', async () => {
  expect(await laidAfter([1, 0])).toBe(0);
});

test('a place lit since lays the light again', async () => {
  expect(await laidAfter([1, 1])).toBe(1);
});

test('nothing is laid before the save is read, so no tiles load for towers or lights it has not opened', async () => {
  progress.value = null;
  data.value = { beacons: [tower('Tower01')], camps: [camp(0)], lit_spots: [] } as unknown as MapData;
  await settled(); // the masks the earlier tests' layers were still laying
  uncovered.value = {};
  clipToTowers(new TileLayer(), { layer: 'surface', area: [0, -1, 1, 0], url: (t) => `/wait/${t}.png` }, composer);
  clipToLight(new TileLayer(), 'below', composer);
  await settled();

  expect(asked.filter((urls) => urls[0]?.startsWith('/wait/'))).toEqual([]);
  expect(uncovered.value).toEqual({});
});

function cutsDrawn(tiles: TileLayer): number {
  let drawn = 0;
  const ctx = { save() {}, restore() {}, drawImage: () => drawn++ };
  const pixel = spyOn(map, 'getPixelFromCoordinate').mockReturnValue([0, 0]);
  tiles.dispatchEvent(new RenderEvent('postrender', [1, 0, 0, 1, 0, 0], undefined, ctx as never));
  pixel.mockRestore();
  return drawn;
}

test('before the save is read the map stays cut away, so nothing it has not uncovered shows', () => {
  progress.value = null;
  const tiles = new TileLayer();
  clipToTowers(tiles, { layer: 'surface', area: [0, -1, 1, 0], url: (t) => `/cut/${t}.png` }, composer);

  expect(cutsDrawn(tiles)).toBe(1);
});
