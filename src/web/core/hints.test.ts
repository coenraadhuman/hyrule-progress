import { afterEach, beforeEach, expect, test } from 'bun:test';
import { GAME } from './game.ts';
import { placeName, puzzleStart } from './hints.ts';
import { setWords } from './i18n.ts';
import { pathsOf } from './map/paths.ts';
import { revealable } from './reveal.ts';
import { hideHints } from './state.ts';

const at = { x: 1, y: 2, z: 3 };
const race = { position: at, path: { start: at, end: { x: 9, y: 2, z: 9 } } };

beforeEach(() => {
  hideHints.value = false;
  revealable.value = {};
});

afterEach(() => {
  hideHints.value = false;
  setWords({ lang: 'USen', locale: 'en-US', strings: {} });
});

test("a Korok's race has its route and a start to teleport to, while hints show", () => {
  expect([pathsOf(GAME.cats[0], race, false).length > 0, puzzleStart(race)]).toEqual([true, at]);
});

test('with hints hidden, neither the route nor where the puzzle starts is given away', () => {
  hideHints.value = true;

  expect([pathsOf(GAME.cats[0], race, false), puzzleStart(race)]).toEqual([[], undefined]);
});

test("with hints hidden a Korok is named without its puzzle's kind, on the map and in search", () => {
  setWords({ lang: 'USen', locale: 'en-US', strings: { 'one.gem': 'Gem', 'name.typed': '{name}: {type}' } });
  const shown = placeName(GAME.cats[0], { position: at, type: 'Rock' });
  hideHints.value = true;

  expect([shown, placeName(GAME.cats[0], { position: at, type: 'Rock' })]).toEqual(['Gem: Rock', 'Gem']);
});
