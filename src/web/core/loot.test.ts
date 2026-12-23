import { afterEach, beforeEach, expect, test } from 'bun:test';
import { CATS } from './cats.ts';
import type { Cat } from './game.ts';
import { lootNote, lootShown, seenAs } from './loot.ts';
import { hideLoot } from './state.ts';

const at = { x: 1, y: 42, z: 3 };
const chest = { position: at, drop: 'Gem_01', display_name: 'Ruby' };
const gem = CATS.find((c) => c.key === 'gem') as Cat;
const crate: Cat = { key: 'crate', data: 'crates', icon: 'crate', group: 'finds', looksLike: 'gem' };

beforeEach(() => { hideLoot.value = false; });
afterEach(() => { hideLoot.value = false; });

test('while loot shows, a chest says what it holds, also among others in the same spot', () => {
  expect([lootShown(false), lootNote(chest, false)]).toEqual([true, 'Ruby']);
});

test('with loot hidden, an unopened chest keeps what it holds to itself: others in its spot are told apart by height', () => {
  hideLoot.value = true;

  expect([lootShown(false), lootNote(chest, false)]).toEqual([false, 'stack.height']);
});

test('an opened chest still says what it held: you have seen it', () => {
  hideLoot.value = true;

  expect([lootShown(true), lootNote(chest, true)]).toEqual([true, 'Ruby']);
});

test('with loot hidden, an unopened chest of a telling kind looks like any other until opened', () => {
  hideLoot.value = true;

  expect([seenAs(crate, false), seenAs(crate, true)]).toEqual([gem, crate]);
});

test('while loot shows, every kind looks like itself', () => {
  expect(seenAs(crate, false)).toBe(crate);
});

test('a kind made to look like one the game does not have stays itself', () => {
  hideLoot.value = true;

  expect(seenAs({ ...crate, looksLike: 'none' }, false).key).toBe('crate');
});
