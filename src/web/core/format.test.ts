import { afterEach, expect, test } from 'bun:test';
import { coords, fmtDist, fmtTime, savedAt, savedTime, withAlpha } from './format.ts';
import { setWords } from './i18n.ts';

afterEach(() => setWords({ lang: 'USen', locale: 'en-US', strings: {} }));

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

const SAVED = 1766500000; // a save's time, in seconds

test("dates and times follow the computer's own format, not the language of the game text", () => {
  setWords({ lang: 'USen', locale: 'en-US', clock: 'en-GB', strings: {} });

  expect(savedAt(SAVED)).toMatch(/^\d{2}\/\d{2}\/\d{4}, \d{2}:\d{2}:\d{2}$/);
  expect(savedTime(SAVED)).toMatch(/^\d{2}:\d{2}:\d{2}$/);
});

test('where the computer does not say (a phone on the network), the browser\'s own format is used', () => {
  setWords({ lang: 'EUde', locale: 'de-DE', clock: null, strings: {} });

  expect(savedAt(SAVED, { dateStyle: 'short' })).toBe(new Date(SAVED * 1000).toLocaleString(undefined, { dateStyle: 'short' }));
});
