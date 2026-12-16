import { afterEach, describe, expect, test } from 'bun:test';
import { catByKey, doneWords, groupLabel, label, LEGEND, NAMES, objName, oneOf, placesOf, stackNote } from './cats.ts';
import { setWords } from './i18n.ts';
import type { Place } from './types.ts';

const at = { x: 1, y: 2.4, z: 3 };
const gem = catByKey('gem');
const camp = catByKey('camp');

afterEach(() => setWords({ lang: 'USen', locale: 'en-US', strings: {} }));

describe('names', () => {
  test("label a category, its group and one of its kind in the game text's language", () => {
    setWords({ lang: 'USen', locale: 'en-US', strings: { 'cat.gem': 'Gems', 'group.finds': 'Finds', 'one.gem': 'Gem' } });

    expect([label(gem), groupLabel(gem), oneOf(gem), oneOf(camp)]).toEqual(['Gems', 'Finds', 'Gem', 'cat.camp']);
  });

  test('name a marker by its own name, number, contents or puzzle type', () => {
    setWords({ lang: 'USen', locale: 'en-US', strings: { 'one.gem': 'Gem', 'name.typed': '{name}: {type}', 'name.numbered': '#{n} {name}' } });

    expect(objName(gem, { position: at, display_name: 'Shiny' })).toBe('Shiny');
    expect(objName(gem, { position: at, drop: 'Arrow' })).toBe('Gem');
    expect(objName(gem, { position: at, number: 4 })).toBe('#4 Gem');
    expect(objName(gem, { position: at, number: 4, display_name: 'Lake' })).toBe('#4 Lake');
    expect(objName(gem, { position: at, type: 'Rock' })).toBe('Gem: Rock');
    expect(objName(gem, { position: at })).toBe('Gem');
  });

  test("tell look-alikes apart by a chest's contents, else the height", () => {
    expect(stackNote({ position: at, drop: 'Arrow' })).toBe('Arrow');
    expect(stackNote({ position: at, drop: 'Arrow', display_name: 'Arrow x5' })).toBe('Arrow x5');
    expect(stackNote({ position: at })).toBe('stack.height');
  });
});

describe('doneWords', () => {
  test("say what done means for a category: its own words, another's, or the default", () => {
    expect(doneWords(gem)).toEqual(['done.gem.yes', 'done.gem.no']);
    expect(doneWords(catByKey('beacon'))).toEqual(['done.camp.yes', 'done.camp.no']);
    expect(doneWords(catByKey('beast'))).toEqual(['done.yes', 'done.no']);
  });
});

describe('the legend', () => {
  test('has every category and the place names', () => {
    expect(LEGEND.map((c) => c.key)).toEqual(['gem', 'beacon', 'camp', 'beast', 'well', 'memory', NAMES]);
  });

  test("lists a category's places from the map data, none before it is loaded", () => {
    const gems: Place[] = [{ position: at }];

    expect(placesOf({ gems }, gem)).toBe(gems);
    expect(placesOf({}, gem)).toEqual([]);
    expect(placesOf(null, gem)).toEqual([]);
  });

  test('finds a category by its key', () => {
    expect(() => catByKey('nothing')).toThrow('nothing');
  });
});
