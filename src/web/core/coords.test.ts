import { expect, test } from 'bun:test';
import { distance, firstResolution, fromXY, MAP_AREA, ptPos, ptXY, resOf, scaleAt, SIZE, toXY, zoomOf } from './coords.ts';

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

test('the map picture first fills the screen top to bottom: all of it beside the panel on a PC', () => {
  const res = firstResolution(860);

  expect([(MAP_AREA[3] - MAP_AREA[1]) / res, SIZE / res <= 1080]).toEqual([860, true]);
});

test('on an upright phone the map picture fills the screen, with no empty bands above and below it', () => {
  const res = firstResolution(874);

  expect([(MAP_AREA[3] - MAP_AREA[1]) / res, SIZE / res > 402]).toEqual([874, true]);
});
