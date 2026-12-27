import { afterEach, expect, test } from 'bun:test';
import { revealable, type Uncovered, uncovered } from '../reveal.ts';
import { reveal } from '../state.ts';
import { needsTile } from './tilecover.ts';

const HALVES: Uncovered = { alpha: Uint8ClampedArray.from([255, 255, 0, 0, 255, 255, 0, 0]), width: 4, height: 2, extent: [0, -20, 40, 0] }; // the left half uncovered
const ALL = { ...HALVES, alpha: new Uint8ClampedArray(64).fill(255), width: 16, height: 4 };
const NONE = { ...ALL, alpha: new Uint8ClampedArray(64) };
const MIDDLE = [10, -15, 30, -5];

afterEach(() => {
  revealable.value = {};
  uncovered.value = {};
});

const reveals = (area?: Uncovered) => {
  reveal.value = true;
  revealable.value = { surface: ['Tower01'] };
  uncovered.value = area ? { surface: area } : {};
};
const needs = (extent: number[]) => [needsTile('surface', 'map', extent), needsTile('surface', 'blueprint', extent)];

test('the map needs only the tiles the masks let through, the blueprint only the ones they leave', () => {
  reveals(ALL);
  expect(needs(MIDDLE)).toEqual([true, false]);

  reveals(NONE);
  expect(needs(MIDDLE)).toEqual([false, true]);
});

test('a tile on the edge of what the masks uncover needs both, a pixel either side counted for their soft edge', () => {
  reveals(HALVES);

  expect(needs([0, -20, 20, 0])).toEqual([true, true]);
  expect(needs([20, -20, 40, 0])).toEqual([true, true]);
  expect(needs([30, -20, 40, 0])).toEqual([false, true]);
});

test('only the part of a tile the masks cover counts, and a tile beyond them is dark', () => {
  reveals(ALL);

  expect(needs([30, -20, 50, 0])).toEqual([true, false]);
  expect(needs([50, -20, 60, 0])).toEqual([false, true]);
});

test('until the masks are laid every tile is needed, so the map opens without waiting for them', () => {
  reveals();

  expect(needs(MIDDLE)).toEqual([true, true]);
});

test('with the reveal off every tile of the map is needed', () => {
  reveals(ALL);
  reveal.value = false;

  expect(needsTile('surface', 'map', [50, -20, 60, 0])).toBe(true);
});
