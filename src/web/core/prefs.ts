// View settings (legend, filters, layer, tab, ...) are kept by the app in config.json (/api/prefs), so they survive
// restarts and a port change, and are the same in the app window and the browser. Read once, before the page sets
// itself up (boot.ts); the browser's localStorage is only a fallback. A phone (the network view) keeps its own, in
// its browser only.

const SEND_AFTER_MS = 300;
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
  readonly fresh: boolean; // nothing kept yet, by the app or the browser: the very first start
}

function readLocal<T>(key: string, fallback: T): T {
  try {
    const v = localStorage.getItem(key);
    return v === null ? fallback : (JSON.parse(v) as T);
  } catch {
    return fallback;
  }
}

function keptInBrowser(prefix: string): boolean {
  try {
    return Object.keys(localStorage).some((k) => k.startsWith(prefix));
  } catch {
    return false;
  }
}

// Changes wait until the clicks stop for SEND_AFTER_MS, then go to the app together.
interface Outbox extends Pick<StoreOptions, 'send' | 'schedule'> {
  pending: Prefs;
  cancel: () => void;
}
function sendNow(out: Outbox): void {
  out.cancel();
  const body = out.pending;
  out.pending = {};
  if (Object.keys(body).length) out.send(body);
}
function sendSoon(out: Outbox, key: string, value: unknown): void {
  out.pending[key] = value;
  out.cancel();
  out.cancel = out.schedule(() => sendNow(out), SEND_AFTER_MS);
}

function keeper({ prefs, prefix, remote }: StoreOptions, out: Outbox): Store['set'] {
  return (key, value) => {
    prefs[key] = value;
    localStorage.setItem(prefix + key, JSON.stringify(value));
    if (!remote) sendSoon(out, key, value);
  };
}

export function createStore(options: StoreOptions): Store {
  const { prefs, prefix, send, schedule } = options;
  const out: Outbox = { pending: {}, cancel: () => {}, send, schedule };
  return {
    get: <T>(key: string, fallback: T) => (key in prefs ? (prefs[key] as T) : readLocal(prefix + key, fallback)),
    set: keeper(options, out),
    flush: () => sendNow(out),
    fresh: !Object.keys(prefs).length && !keptInBrowser(prefix),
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
  get fresh() {
    return current.fresh;
  },
};
