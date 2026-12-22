import { afterEach, beforeEach, expect, test } from 'bun:test';
import { findPlaces } from './places.ts';
import { revealable, uncovered } from './reveal.ts';
import { data, mystery, progress, reveal } from './state.ts';
import type { MapData } from './types.ts';

const at = (y = 1) => ({ x: 0, y, z: 0 });
const named = (display_name: string, y?: number) => ({ display_name, position: at(y) });

beforeEach(() => {
  data.value = {
    camps: [named('Old Mill'), named('Millbrook', -5), named('Quiet Camp')],
    beacons: [named('Mill Tower')],
    gems: [named('Mill Gem')],
  } as unknown as MapData;
  progress.value = { slot: 0, mtime: 0, playtime: 0, done: { camp: [0, 1, 0] } };
  mystery.value = false;
  reveal.value = true;
  revealable.value = {};
  uncovered.value = {};
});
// the setting is the page's own: other test files start without it
afterEach(() => {
  revealable.value = {};
  uncovered.value = {};
});

const names = (q: string) => findPlaces(q).map((h) => h.name);

test('suggests the places named with what is typed: names starting with it first, then a word in them', () => {
  expect(names('mill')).toEqual(['Mill Tower', 'Millbrook', 'Old Mill']);
});

test('suggests only places worth going to, never a gem or the like', () => {
  expect(names('gem')).toEqual([]);
});

test('says which kind of place and which layer each one is on', () => {
  const [brook] = findPlaces('millbrook');

  expect([brook.cat.key, brook.i, brook.layer]).toEqual(['camp', 1, 'below']);
});

test('waits for two letters', () => {
  expect(names('m')).toEqual([]);
});

test('in spoiler-free mode suggests only what was found: a ? never matches', () => {
  mystery.value = true;

  expect(names('mill')).toEqual(['Millbrook']);
});

test('suggests a handful at most', () => {
  data.value = { camps: Array.from({ length: 20 }, (_, i) => named(`Camp ${i}`)) } as unknown as MapData;

  expect(findPlaces('camp')).toHaveLength(8);
});

test("never suggests a place you haven't found where no tower has uncovered the map", () => {
  revealable.value = { surface: ['Tower01'] }; // and no tower opened: all of the surface is the blueprint

  expect(names('mill')).toEqual(['Millbrook']); // below the surface, which no tower uncovers
});
