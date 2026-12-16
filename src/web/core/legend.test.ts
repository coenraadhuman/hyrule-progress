import { expect, test } from 'bun:test';
import { firstHidden, withNewLayers } from './legend.ts';

test("the legend hides at first what a new player wouldn't see, a phone even more", () => {
  expect([...firstHidden(false)]).toEqual(['camp', 'beast', 'well']);
  expect([...firstHidden(true)]).toEqual(['beacon', 'camp', 'beast', 'well', 'memory']);
});

test('the legend hides a layer added since it was kept as a new player would see it', () => {
  const known = ['gem', 'beacon', 'camp', 'beast', 'memory', 'names'];

  expect([...(withNewLayers(new Set(['gem']), known, false) ?? [])]).toEqual(['gem', 'well']);
  expect(withNewLayers(new Set(['gem']), [...known, 'well'], false)).toBeNull();
});
