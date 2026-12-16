import { afterEach, describe, expect, test } from 'bun:test';
import { createStore, setStore, type Store } from './prefs.ts';
import { firstHidden, hidden, persisted, toggleHidden, withNewLayers } from './state.ts';

const memory = (prefs: Record<string, unknown> = {}): Store =>
  createStore({ prefs, prefix: 'test.', remote: true, send: () => {}, schedule: () => () => {} });

afterEach(() => {
  localStorage.clear();
  setStore(memory());
});

describe('persisted', () => {
  test('starts from what was kept and keeps every change', () => {
    const store = memory({ mode: 'done' });
    setStore(store);

    const mode = persisted('mode', 'missing');
    mode.value = 'all';

    expect(store.get('mode', '')).toBe('all');
  });

  test('can keep a value in another shape than the one it is used in', () => {
    const store = memory({ off: ['gem'] });
    setStore(store);

    const off = persisted('off', new Set<string>(), { read: (v: string[]) => new Set(v), write: (s) => [...s] });
    off.value = new Set([...off.value, 'camp']);

    expect(store.get<string[]>('off', [])).toEqual(['gem', 'camp']);
  });
});

describe('the legend', () => {
  test("hides at first what a new player wouldn't see, a phone even more", () => {
    expect([...firstHidden(false)]).toEqual(['camp', 'beast', 'well']);
    expect([...firstHidden(true)]).toEqual(['beacon', 'camp', 'beast', 'well', 'memory']);
  });

  test('hides a layer added since the legend was kept as a new player would see it', () => {
    const known = ['gem', 'beacon', 'camp', 'beast', 'memory', 'names'];

    expect([...(withNewLayers(new Set(['gem']), known, false) ?? [])]).toEqual(['gem', 'well']);
    expect(withNewLayers(new Set(['gem']), [...known, 'well'], false)).toBeNull();
  });

  test('switches a layer on and off', () => {
    hidden.value = new Set(['gem']);

    toggleHidden('gem');
    toggleHidden('camp');

    expect([...hidden.value]).toEqual(['camp']);
  });
});
