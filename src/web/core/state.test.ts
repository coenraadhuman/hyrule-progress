import { afterEach, expect, test } from 'bun:test';
import { createStore, setStore, type Store } from './prefs.ts';
import { hidden, persisted, toggleHidden } from './state.ts';

const memory = (prefs: Record<string, unknown> = {}): Store =>
  createStore({ prefs, prefix: 'test.', remote: true, send: () => {}, schedule: () => () => {} });

afterEach(() => {
  localStorage.clear();
  setStore(memory());
});

test('persisted starts from what was kept and keeps every change', () => {
  const store = memory({ mode: 'done' });
  setStore(store);

  const mode = persisted('mode', 'missing');
  mode.value = 'all';

  expect(store.get('mode', '')).toBe('all');
});

test('persisted can keep a value in another shape than the one it is used in', () => {
  const store = memory({ off: ['gem'] });
  setStore(store);

  const off = persisted('off', new Set<string>(), { read: (v: string[]) => new Set(v), write: (s) => [...s] });
  off.value = new Set([...off.value, 'camp']);

  expect(store.get<string[]>('off', [])).toEqual(['gem', 'camp']);
});

test('the legend switches a layer on and off', () => {
  hidden.value = new Set(['gem']);

  toggleHidden('gem');
  toggleHidden('camp');

  expect([...hidden.value]).toEqual(['camp']);
});
