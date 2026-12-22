import { afterEach, describe, expect, test } from 'bun:test';
import { layerName, locale, num, setWords, t, tData, tMsg, tn } from './i18n.ts';

const WORDS = {
  lang: 'EUnl',
  locale: 'nl-NL',
  strings: {
    hello: 'Hallo {name}',
    'badge.slots.one': '{n} slot',
    'badge.slots.other': '{n} slots',
    'layer.below': 'Beneden',
    'msg.slot': 'Slot {n} onleesbaar: {error}',
    'msg.drawing': 'Tekent {layer} {i}/{n}',
    'data.stone': 'Steen {n}',
    'ui.html': '<b>vet</b>',
    server: { 'Known message': 'Bekend bericht' },
    data: { 'Lift the rock': 'Til de steen op' },
  },
};

afterEach(() => setWords({ lang: 'USen', locale: 'en-US', strings: {} }));

test('t fills in the words it has, and gives the key back for one it lacks', () => {
  setWords(WORDS);

  expect(t('hello', { name: 'Zelda' })).toBe('Hallo Zelda');
  expect(t('hello')).toBe('Hallo {name}');
  expect(t('missing.key')).toBe('missing.key');
});

test('a number is written the way the language writes it', () => {
  expect(num(12345)).toBe('12,345');
  setWords(WORDS);
  expect(num(12345)).toBe('12.345');
});

test('t leaves a blank it has nothing for as it is', () => {
  setWords(WORDS);

  expect(t('hello', { other: 1 })).toBe('Hallo {name}');
});

test('t picks the plural form for the number, falling back to other', () => {
  setWords(WORDS);

  expect(tn('badge.slots', 1)).toBe('1 slot');
  expect(tn('badge.slots', 3)).toBe('3 slots');
  expect(tn('no.such', 2)).toBe('no.such.other');
});

test('the words name a map layer and say which locale they are in', () => {
  setWords(WORDS);

  expect(layerName('below')).toBe('Beneden');
  expect(locale()).toBe('nl-NL');
  expect(document.documentElement.lang).toBe('nl-NL');
});

describe('tMsg', () => {
  test("looks the server's English messages up by their text, or by a pattern", () => {
    setWords(WORDS);

    expect(tMsg('Known message')).toBe('Bekend bericht');
    expect(tMsg('could not read slot 2: broken')).toBe('Slot 2 onleesbaar: broken');
    expect(tMsg('RuntimeError: Known message')).toBe('Bekend bericht');
    expect(tMsg('Drawing the below map… 3/9')).toBe('Tekent Beneden 3/9');
    expect(tMsg('Something new')).toBe('Something new');
    expect(tMsg('')).toBe('');
  });
});

describe('tData', () => {
  test("looks the map data's English labels up, or the game's numbered names", () => {
    setWords(WORDS);

    expect(tData('Lift the rock')).toBe('Til de steen op');
    expect(tData('Stone 4')).toBe('Steen 4');
    expect(tData('Other')).toBe('Other');
    expect(tData('')).toBe('');
  });
});
