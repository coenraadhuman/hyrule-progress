import { afterEach, beforeEach, expect, test } from 'bun:test';
import { toXY } from './coords.ts';
import { data, progress } from './state.ts';
import { exposeForTests } from './testing.ts';

type Handle = { nearest: (key: string, layer?: string, having?: string) => number[] | null };
const at = (x: number, y = 0) => ({ x, y, z: 0 });
const plain = { position: at(10) };
const iced = { position: at(20), hint: 'ice' };
const opened = { position: at(15), hint: 'sand' };
const below = { position: at(5, -5), hint: 'vine' };

function hyrule(): Handle {
  exposeForTests();
  return (window as unknown as { hyrule: Handle }).hyrule;
}

beforeEach(() => {
  data.value = { gems: [plain, iced, opened, below] };
  progress.value = { slot: 0, mtime: 0, playtime: 0, player: at(0), done: { gem: [false, false, true, false] } };
});

afterEach(() => {
  data.value = null;
  progress.value = null;
});

test('nearest: the closest one to Link not done yet, on the layer asked for', () => {
  expect(hyrule().nearest('gem', 'surface')).toEqual(toXY(plain.position));
});

test('nearest: of those, the closest with a field set', () => {
  expect(hyrule().nearest('gem', 'surface', 'hint')).toEqual(toXY(iced.position));
  expect(hyrule().nearest('gem', 'below', 'hint')).toEqual(toXY(below.position));
});
