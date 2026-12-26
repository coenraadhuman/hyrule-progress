import { expect, test } from 'bun:test';
import { LEGEND, UNK } from './cats.ts';
import { firstHidden, keepFirstStart, withNewLayers } from './legend.ts';
import { createStore } from './prefs.ts';

test("the legend hides at first what a new player wouldn't see, a phone even more", () => {
  expect([...firstHidden(false)]).toEqual(['crate', 'camp', 'beast', 'well']);
  expect([...firstHidden(true)]).toEqual(['crate', 'beacon', 'camp', 'beast', 'well', 'memory']);
});

test('the legend hides a layer added since it was kept as a new player would see it', () => {
  const known = ['gem', 'crate', 'beacon', 'camp', 'beast', 'memory', 'names'];

  expect([...(withNewLayers(new Set(['gem']), known, false) ?? [])]).toEqual(['gem', 'well']);
  expect(withNewLayers(new Set(['gem']), [...known, 'well'], false)).toBeNull();
});

test('the very first start hides every layer, the ? too, and the steps of quests under way, and ticks every spoiler-free setting, kept at once', () => {
  const store = createStore({ prefs: {}, prefix: 'first.', remote: true, send: () => {}, schedule: () => () => {} });

  keepFirstStart(store);

  const ticked = ['mystery', 'hideHints', 'hideLoot', 'hideQuests', 'hideArmor'].map((k) => store.get(k, false));

  expect([store.get<string[]>('off', []), store.get('qtargets', true), ticked]).toEqual([[...LEGEND.map((c) => c.key), UNK], false, [true, true, true, true, true]]);
});

test('a start with settings kept keeps them', () => {
  const store = createStore({ prefs: { mode: 'all' }, prefix: 'kept.', remote: true, send: () => {}, schedule: () => () => {} });

  keepFirstStart(store);

  expect([store.get('off', null), store.get('mystery', null), store.get('hideHints', null), store.get('qtargets', null)]).toEqual([null, null, null, null]);
});
