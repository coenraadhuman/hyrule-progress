// View settings (legend, filters, layer, tab, ...) are kept by the app in config.json (/api/prefs), so they survive
// restarts and a port change, and are the same in the app window and the browser. Read once, before the page sets
// itself up (boot.ts); the browser's localStorage is only a fallback. A phone (the network view) keeps its own, in
// its browser only.

export const SEND_AFTER_MS = 300;
type Prefs = Record<string, unknown>;

export interface StoreOptions {
  prefs: Prefs; // what the app had kept
  prefix: string; // the browser's copy, under these names
  remote: boolean; // a phone: never sent to the app
  send: (changed: Prefs) => void;
  schedule: (run: () => void, ms: number) => () => void; // returns its cancel
}

export interface Store {
  get<T>(key: string, fallback: T): T;
  set(key: string, value: unknown): void;
  flush(): void; // closing the window right after a click: send what's still waiting
}

function readLocal<T>(key: string, fallback: T): T {
  try {
    const v = localStorage.getItem(key);
    return v == null ? fallback : (JSON.parse(v) as T);
  } catch {
    return fallback;
  }
}

export function createStore({ prefs, prefix, remote, send, schedule }: StoreOptions): Store {
  let pending: Prefs = {};
  let cancel = () => {};
  const flush = () => {
    cancel();
    if (!Object.keys(pending).length) return;
    const body = pending;
    pending = {};
    send(body);
  };
  return {
    get: <T>(key: string, fallback: T) => (key in prefs ? (prefs[key] as T) : readLocal(prefix + key, fallback)),
    set(key, value) {
      prefs[key] = value;
      localStorage.setItem(prefix + key, JSON.stringify(value));
      if (remote) return;
      pending[key] = value;
      cancel();
      cancel = schedule(flush, SEND_AFTER_MS);
    },
    flush,
  };
}

// The page's store: in memory until boot.ts sets the real one up (and in the tests).
let current: Store = createStore({ prefs: {}, prefix: '', remote: true, send: () => {}, schedule: () => () => {} });
export const setStore = (s: Store): void => {
  current = s;
};
export const store: Store = {
  get: (key, fallback) => current.get(key, fallback),
  set: (key, value) => current.set(key, value),
  flush: () => current.flush(),
};
