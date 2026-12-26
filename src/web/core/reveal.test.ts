import { afterEach, beforeEach, expect, test } from 'bun:test';
import { toXY } from './coords.ts';
import { beyondTowers, inBlueprint, lightBalls, lightKey, openedTowers, revealable, revealing, uncovered, uncoveredRuns } from './reveal.ts';
import { data, progress, reveal } from './state.ts';
import type { MapData } from './types.ts';

const tower = (internal_name: string) => ({ internal_name, position: { x: 0, y: 0, z: 0 } });

beforeEach(() => {
  data.value = { beacons: [tower('Tower01'), tower('Tower02'), tower('Tower03')] } as unknown as MapData;
  progress.value = { slot: 1, mtime: 1, playtime: 1, done: { beacon: [1, 0, true] } };
  reveal.value = true;
  revealable.value = { surface: ['Tower01'] };
  uncovered.value = {};
});
// the setting is the page's own: other test files start without it
afterEach(() => {
  revealable.value = {};
  uncovered.value = {};
});

test('the towers opened are those the save has done', () => {
  expect(openedTowers()).toEqual(['Tower01', 'Tower03']);
});

test('with no save read yet, no tower is opened', () => {
  progress.value = null;

  expect(openedTowers()).toEqual([]);
});

test('a layer is uncovered tower by tower when the setting is on and its towers were drawn at setup', () => {
  expect(revealing('surface')).toBe(true);
  expect(revealing('below')).toBe(false);

  reveal.value = false;

  expect(revealing('surface')).toBe(false);
});

const west = { x: -3000, y: 0, z: 0 }; // on the left half of the map
const east = { x: 3000, y: 0, z: 0 };
// the whole map, its west half uncovered
const WEST_ONLY = { alpha: new Uint8ClampedArray([255, 0]), width: 2, height: 1, extent: [0, -1500, 1500, 0] };
const beacon = (position: { x: number; y: number; z: number }, i = 1) => beyondTowers('beacon', i, { position });

test("a place where the towers haven't uncovered the map is beyond them; one they have, isn't", () => {
  uncovered.value = { surface: WEST_ONLY };

  expect(beacon(east)).toBe(true);
  expect(beacon(west)).toBe(false);
});

test('a place done or found is never beyond the towers: the game shows it', () => {
  uncovered.value = { surface: WEST_ONLY };
  progress.value = { slot: 1, mtime: 1, playtime: 1, done: { beacon: [1] }, found: { beacon: [0, 1] } };

  expect([beacon(east, 0), beacon(east, 1), beacon(east, 2)]).toEqual([false, false, true]);
});

test('while the masks are still being laid, every place not done is beyond the towers', () => {
  expect(beacon(west)).toBe(true);
});

test('with the setting off, or on a layer the towers do not uncover, no place is beyond them', () => {
  uncovered.value = { surface: WEST_ONLY };
  const below = { x: 3000, y: -500, z: 0 };

  expect(beacon(below)).toBe(false);
  reveal.value = false;
  expect(beacon(east)).toBe(false);
});

test("a spot's name, such as a region's, stays off the map where it is still the blueprint", () => {
  uncovered.value = { surface: WEST_ONLY };

  expect(inBlueprint({ position: east })).toBe(true);
  expect(inBlueprint({ position: west })).toBe(false);
});

test('a line on the map keeps only its runs the towers have uncovered', () => {
  uncovered.value = { surface: WEST_ONLY };
  const [w, e] = [toXY(west), toXY(east)];

  expect(uncoveredRuns('surface', [w, w, e, w, e, e, w])).toEqual([[w, w], [w], [w]]);
});

test('with the setting off, a line is drawn whole', () => {
  reveal.value = false;
  const [w, e] = [toXY(west), toXY(east)];

  expect(uncoveredRuns('surface', [w, e])).toEqual([[w, e]]);
});

const camp = (internal_name: string, x: number, metaball?: [number, number]) => ({ internal_name, metaball, position: { x, y: 0, z: 0 } });
const spot = (lightroots: string[]) => ({ position: { x: 50, y: 0, z: 0 }, radius: 2, lightroots });
function lightData(): void {
  data.value = { camps: [camp('Camp01', 0, [2, 1]), camp('Camp02', 1000)], lit_spots: [spot(['Camp01']), spot(['Camp01', 'Camp02'])] } as unknown as MapData;
  progress.value = { slot: 1, mtime: 1, playtime: 1, done: { camp: [1, 0] } };
}

test('the lit layer is uncovered by the light once setup has read what lights it', () => {
  expect(revealing('below')).toBe(false); // data from before the Depths mask

  lightData();

  expect(revealing('below')).toBe(true);
  reveal.value = false;
  expect(revealing('below')).toBe(false);
});

test('the light comes from the places the save has done, with their scales, and the spots all theirs light', () => {
  lightData();

  expect(lightBalls()).toEqual([
    { x: 0, z: 0, reach: 1000, sign: 1 },
    { x: 1000, z: 0, reach: 300, sign: -1 },
    { x: 50, z: 0, reach: 100, sign: 1 },
  ]);
});

test('the light is laid again when the save lights another place or the places change', () => {
  lightData();
  const first = lightKey();

  progress.value = { slot: 1, mtime: 2, playtime: 1, done: { camp: [1, 1] } };
  const lit = lightKey();
  data.value = { ...data.value, camps: [] } as unknown as MapData;

  expect(new Set([first, lit, lightKey()]).size).toBe(3);
});
