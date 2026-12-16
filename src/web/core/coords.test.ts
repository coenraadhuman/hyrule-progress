import { expect, test } from 'bun:test';
import { distance, fromXY, ptPos, ptXY, resOf, scaleAt, toXY, zoomOf } from './coords.ts';

test("the game's middle is the map's, north up", () => {
  expect(toXY({ x: 0, z: 0 })).toEqual([750, -750]);
  expect(toXY({ x: 800, z: -800 })).toEqual([850, -650]);
  expect(fromXY([850, -650])).toEqual({ x: 800, z: -800 });
  expect(ptXY([800, 5, -800])).toEqual([850, -650]);
  expect(ptPos([1, 2, 3])).toEqual({ x: 1, y: 2, z: 3 });
});

test('a zoom is a power of two of pixels per map unit', () => {
  expect(resOf(3)).toBe(0.125);
  expect(zoomOf(0.125)).toBe(3);
  expect(distance([0, 0], [3, 4])).toBe(5);
});

test('markers grow as the map zooms in', () => {
  expect([-1.5, -0.5, 0.5, 1.5, 4].map(scaleAt)).toEqual([0.5, 0.65, 0.85, 1, 1.15]);
});
