import { beforeEach, expect, test } from 'bun:test';
import { openedTowers, revealable, revealing, toAlpha } from './reveal.ts';
import { data, progress, reveal } from './state.ts';
import type { MapData } from './types.ts';

const tower = (internal_name: string) => ({ internal_name, position: { x: 0, y: 0, z: 0 } });

beforeEach(() => {
  data.value = { beacons: [tower('Tower01'), tower('Tower02'), tower('Tower03')] } as unknown as MapData;
  progress.value = { slot: 1, mtime: 1, playtime: 1, done: { beacon: [1, 0, true] } };
  reveal.value = true;
  revealable.value = { surface: ['Tower01'] };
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

test("a mask's white becomes what it lets through: its pixels' alpha", () => {
  const px = new Uint8ClampedArray([200, 200, 200, 255, 0, 0, 0, 255]);

  toAlpha(px);

  expect([...px]).toEqual([255, 255, 255, 200, 255, 255, 255, 0]);
});
