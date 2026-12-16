import { beforeEach, describe, expect, test } from 'bun:test';
import { createStore, type StoreOptions } from './prefs.ts';

class Clock {
  waiting: (() => void) | null = null;
  schedule = (run: () => void) => {
    this.waiting = run;
    return () => {
      this.waiting = null;
    };
  };
  fire() {
    const run = this.waiting;
    this.waiting = null;
    run?.();
  }
}

let sent: Record<string, unknown>[];
let clock: Clock;
const options = (more: Partial<StoreOptions> = {}): StoreOptions => ({
  prefs: {},
  prefix: 'fake.',
  remote: false,
  send: (body) => sent.push(body),
  schedule: clock.schedule,
  ...more,
});

beforeEach(() => {
  sent = [];
  clock = new Clock();
  localStorage.clear();
});

describe('createStore', () => {
  test("reads the app's settings first, then the browser's copy, then the default", () => {
    localStorage.setItem('fake.mode', '"done"');
    localStorage.setItem('fake.broken', '{nope');
    const store = createStore(options({ prefs: { layer: 'below' } }));

    expect(store.get('layer', 'surface')).toBe('below');
    expect(store.get('mode', 'missing')).toBe('done');
    expect(store.get('tab', 'map')).toBe('map');
    expect(store.get('broken', 1)).toBe(1);
  });

  test('sends what changed together, once things are quiet', () => {
    const store = createStore(options());

    store.set('mode', 'all');
    store.set('tab', 'quests');

    expect(sent).toEqual([]);
    clock.fire();
    expect(sent).toEqual([{ mode: 'all', tab: 'quests' }]);
    expect(store.get('mode', 'missing')).toBe('all');
    expect(localStorage.getItem('fake.tab')).toBe('"quests"');
  });

  test('sends what is still waiting at once when the page closes, and nothing when nothing is', () => {
    const store = createStore(options());
    store.flush();

    store.set('slot', 2);
    store.flush();

    expect(sent).toEqual([{ slot: 2 }]);
    expect(clock.waiting).toBeNull();
  });

  test("keeps a phone's settings in its own browser only, under their own names", () => {
    const store = createStore(options({ prefix: 'fake.phone.', remote: true }));

    store.set('mode', 'done');
    clock.fire();

    expect(sent).toEqual([]);
    expect(localStorage.getItem('fake.phone.mode')).toBe('"done"');
  });
});
