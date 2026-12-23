import { expect, test } from 'bun:test';
import { type Box, panToShow } from './popupfit.ts';

const MARGIN = 12;

const MAP: Box = { left: 0, top: 0, right: 1000, bottom: 800 };
const PILL: Box = { left: 420, top: 12, right: 580, bottom: 52 };
const TARGET_BAR: Box = { left: 400, top: 740, right: 600, bottom: 780 };
const box = ([left, top]: number[], [width, height]: number[]): Box => ({ left, top, right: left + width, bottom: top + height });

test('a popup well inside the map, clear of its buttons, stays where it is', () => {
  expect(panToShow(box([300, 300], [200, 150]), MAP, [PILL])).toEqual([0, 0]);
});

test('a popup under the Play / Link pill is moved down to just below it', () => {
  const [dx, dy] = panToShow(box([400, 30], [200, 150]), MAP, [PILL]);

  expect([dx, 30 + dy]).toEqual([0, PILL.bottom + MARGIN]);
});

test('a popup beside the pill, not under it, only keeps off the map edge', () => {
  const [, dy] = panToShow(box([100, 5], [200, 150]), MAP, [PILL]);

  expect(5 + dy).toBe(MAP.top + MARGIN);
});

test('a popup over the target bar at the bottom is moved up above it', () => {
  const [, dy] = panToShow(box([450, 650], [200, 150]), MAP, [TARGET_BAR]);

  expect(800 + dy).toBe(TARGET_BAR.top - MARGIN);
});

test('a popup off the side of the map comes back in', () => {
  const [left] = panToShow(box([-50, 300], [200, 150]), MAP, []);
  const [right] = panToShow(box([900, 300], [200, 150]), MAP, []);

  expect([-50 + left, 1100 + right]).toEqual([MARGIN, MAP.right - MARGIN]);
});

test('a popup taller than the room keeps its top in view below the pill, where its title and close are', () => {
  const [, dy] = panToShow(box([400, 100], [200, 900]), MAP, [PILL]);

  expect(100 + dy).toBe(PILL.bottom + MARGIN);
});
