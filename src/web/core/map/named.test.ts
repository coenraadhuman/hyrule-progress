import { afterEach, beforeEach, expect, test } from 'bun:test';
import { CATS } from '../cats.ts';
import type { Cat } from '../game.ts';
import { revealable, uncovered } from '../reveal.ts';
import { data, layer, mystery, progress, reveal } from '../state.ts';
import type { MapData } from '../types.ts';
import { namedPlaces } from './named.ts';

const camp = CATS.find((c) => c.key === 'camp') as Cat;
const town = (display_name: string) => ({ display_name, kind: 'Town', position: { x: 0, y: 0, z: 0 } });
const names = () => namedPlaces(camp).map(({ name }) => name);

beforeEach(() => {
  data.value = { camps: [town('Kakariko'), town('Hateno')] } as unknown as MapData;
  progress.value = { slot: 1, mtime: 1, playtime: 1, done: { camp: [1, 0] } };
  layer.value = 'surface';
  mystery.value = false;
  reveal.value = true;
});
afterEach(() => {
  revealable.value = {};
  uncovered.value = {};
});

test('a place is named on the map at its tier', () => {
  expect(namedPlaces(camp).map(({ tier }) => tier)).toEqual([1, 1]);
});

test('Unfound as ? leaves the place names on the map: only the markers turn into ?', () => {
  mystery.value = true;

  expect(names()).toEqual(['Kakariko', 'Hateno']);
});

test('a place the towers have not uncovered keeps its name to itself until found', () => {
  revealable.value = { surface: ['Tower01'] };

  expect(names()).toEqual(['Kakariko']);
});
