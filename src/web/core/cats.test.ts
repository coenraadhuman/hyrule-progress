import { afterEach, describe, expect, test } from 'bun:test';
import { CATS, doneWords, finaleWaits, groupLabel, label, layerOfPlace, LEGEND, NAMES, objName, oneOf, placesOf, stackNote } from './cats.ts';
import { setWords } from './i18n.ts';
import type { Place } from './types.ts';

const at = { x: 1, y: 2.4, z: 3 };
const [gem, , beacon, camp, beast] = CATS; // the made-up game's (test/fake-game.ts)

afterEach(() => setWords({ lang: 'USen', locale: 'en-US', strings: {} }));

test("names: a category, its group and one of its kind are labelled in the game text's language", () => {
  setWords({ lang: 'USen', locale: 'en-US', strings: { 'cat.gem': 'Gems', 'group.finds': 'Finds', 'one.gem': 'Gem' } });

  expect([label(gem), groupLabel(gem), oneOf(gem), oneOf(camp)]).toEqual(['Gems', 'Finds', 'Gem', 'cat.camp']);
});

test('names: a marker is named by its own name, number, contents or puzzle type', () => {
  setWords({ lang: 'USen', locale: 'en-US', strings: { 'one.gem': 'Gem', 'name.typed': '{name}: {type}', 'name.numbered': '#{n} {name}' } });

  expect(objName(gem, { position: at, display_name: 'Shiny' })).toBe('Shiny');
  expect(objName(gem, { position: at, drop: 'Arrow' })).toBe('Gem');
  expect(objName(gem, { position: at, number: 4 })).toBe('#4 Gem');
  expect(objName(gem, { position: at, number: 4, display_name: 'Lake' })).toBe('#4 Lake');
  expect(objName(gem, { position: at, type: 'Rock' })).toBe('Gem: Rock');
  expect(objName(gem, { position: at })).toBe('Gem');
});

test("names: look-alikes are told apart by a chest's contents, else the height", () => {
  expect(stackNote({ position: at, drop: 'Arrow' })).toBe('Arrow');
  expect(stackNote({ position: at, drop: 'Arrow', display_name: 'Arrow x5' })).toBe('Arrow x5');
  expect(stackNote({ position: at })).toBe('stack.height');
});

describe('doneWords', () => {
  test("say what done means for a category: its own words, another's, or the default", () => {
    expect(doneWords(gem)).toEqual(['done.gem.yes', 'done.gem.no']);
    expect(doneWords(beacon)).toEqual(['done.camp.yes', 'done.camp.no']);
    expect(doneWords(beast)).toEqual(['done.yes', 'done.no']);
  });
});

test('the legend has every category and the place names', () => {
  expect(LEGEND.map((c) => c.key)).toEqual(['gem', 'crate', 'beacon', 'camp', 'beast', 'well', 'memory', NAMES]);
});

test("the legend lists a category's places from the map data, none before it is loaded", () => {
  const gems: Place[] = [{ position: at }];

  expect(placesOf({ gems }, gem)).toBe(gems);
  expect(placesOf({}, gem)).toEqual([]);
  expect(placesOf(null, gem)).toEqual([]);
});

test('a place is on the layer its height is in, unless it names one (a dragon flies over every layer)', () => {
  expect(layerOfPlace({ position: { x: 0, y: -5, z: 0 } })).toBe('below');
  expect(layerOfPlace({ position: { x: 0, y: -5, z: 0 }, layer: 'surface' })).toBe('surface');
});

test("a finale waits until every other one of its kind is done, as the game keeps the last memory back", () => {
  const memory = CATS.find((c) => c.finale) as (typeof CATS)[number];
  const places: Place[] = [{ position: at }, { position: at, last: true }];

  expect([finaleWaits(memory, places, [0, 0]), finaleWaits(memory, places, [1, 0]), finaleWaits(gem, places, [0, 0])]).toEqual([true, false, false]);
});
