// What the page shows, as signals: the panel's components draw from them and the map's effects (map/) draw them
// again whenever one they read changes. The view settings are kept (prefs.ts) under the names they always had.
import { type Signal, signal } from '@preact/signals';
import { LEGEND } from './cats.ts';
import { REMOTE } from './env.ts';
import { GAME } from './game.ts';
import { store } from './prefs.ts';
import type { MapData, OutfitSet, Progress, Quest, Spot } from './types.ts';

interface Shape<T, K> {
  read: (kept: K) => T;
  write: (value: T) => K;
}
// A signal that starts from the kept setting and keeps every change.
export function persisted<T, K = T>(key: string, fallback: T, shape?: Shape<T, K>): Signal<T> {
  const kept = store.get<K | undefined>(key, undefined);
  const s = signal(kept === undefined ? fallback : shape ? shape.read(kept) : (kept as unknown as T));
  let first = true;
  s.subscribe((v) => {
    if (!first) store.set(key, shape ? shape.write(v) : v);
    first = false;
  });
  return s;
}
const asSet = { read: (v: string[]) => new Set(v), write: (s: Set<string>) => [...s] };

// ---------- the legend: which layers are hidden (kept as `off`)
export const firstHidden = (phone: boolean): Set<string> =>
  new Set(LEGEND.filter((c) => !(phone ? c.phone : c.on)).map((c) => c.key));
// Layers added after the legend was kept start the way a new player would see them (most are on, the ~1,200
// treasure chests are off), instead of all showing because they aren't in the kept list. null: nothing new.
export function withNewLayers(off: Set<string>, known: string[], phone: boolean): Set<string> | null {
  const added = LEGEND.filter((c) => !known.includes(c.key));
  if (!added.length) return null;
  return new Set([...off, ...added.filter((c) => !(phone ? c.phone : c.on)).map((c) => c.key)]);
}
export const hidden = persisted('off', firstHidden(REMOTE), asSet);
const known = persisted('known', LEGEND.filter((c) => !c.added).map((c) => c.key));
const migrated = withNewLayers(hidden.value, known.value, REMOTE);
if (migrated) {
  hidden.value = migrated;
  known.value = LEGEND.map((c) => c.key);
}
export function toggleHidden(key: string): void {
  const next = new Set(hidden.value);
  if (!next.delete(key)) next.add(key);
  hidden.value = next;
}

// ---------- view settings
export const slot = persisted<string>('slot', 'latest');
export const layer = persisted('layer', 'surface', { read: (l: string) => (GAME.layers.includes(l) ? l : 'surface'), write: (l) => l });
export const mode = persisted('mode', 'missing'); // the map: missing, done or all
export const tab = persisted('tab', 'map');
export const qmode = persisted('qmode', 'active');
export const omode = persisted('omode', 'missing');
export const qtargets = persisted('qtargets', true);
export const qstarts = persisted('qstarts', false);
export const qsecrets = persisted('qsecrets', false); // hidden quest goals: spoilers, off until asked for
// Spoiler-free: everything not found yet is a plain "?" (no type, name or Korok route)
export const mystery = persisted('mystery', false);
export const qopen = persisted<Record<string, boolean>>('qopen', Object.fromEntries(GAME.qcats.map((k) => [k, true])));
export const oopen = persisted<Record<string, boolean>>('oopen', {});
export const target = persisted<(Spot & { name?: string }) | null>('target', null);
export const search = signal('');

// ---------- what the app sent
export const data = signal<MapData | null>(null);
export const progress = signal<Progress | null>(null);
export const quests = signal<Quest[] | null>(null);
export const outfits = signal<OutfitSet[] | null>(null);
export const outfitStamp = signal(0); // ?v= of the outfit pictures: new after a rebuild
export const openQuest = signal<string | null>(null);
export const openOutfit = signal<string | null>(null);
export const status = signal<{ text: string; cls?: string }>({ text: '' });
export const toastText = signal('');
export const panelOpen = signal(false);
export const mini = signal(false); // the app window shrunk to the mini map (map/mini.ts)
export const bye = signal(false); // the app quit: the page says so
