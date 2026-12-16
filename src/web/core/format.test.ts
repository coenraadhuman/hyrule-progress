import { expect, test } from 'bun:test';
import { coords, fmtDist, fmtTime, withAlpha } from './format.ts';

test('play time is in hours and minutes', () => {
  expect(fmtTime(3 * 3600 + 25 * 60)).toBe('time.hm');
  expect(fmtTime(25 * 60)).toBe('time.m');
});

test('a distance is in metres, from a kilometre on in kilometres', () => {
  expect(fmtDist(42.4)).toBe('42 m');
  expect(fmtDist(1234)).toBe('1.2 km');
});

test('a colour gets its see-through form', () => {
  expect(withAlpha('#ff8000', 0.5)).toBe('rgba(255, 128, 0, 0.5)');
});

test('a spot in the game is shown rounded, its height left out when unknown', () => {
  expect(coords({ x: 1.4, y: 2.6, z: -3.5 })).toBe('x 1 · y 3 · z -3');
  expect(coords({ x: 1, y: null, z: 2 })).toBe('x 1 · z 2');
});
