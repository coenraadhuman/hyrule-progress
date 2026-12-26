// The legend's layers a player starts with hidden. The very first start shows nothing, no quest steps either, with
// all of spoiler-free on, so the map gives nothing away before the player picks what to see; one who has used the app
// before keeps the layers a player always started with: most on, the ~1,200 chests off, a phone even fewer.
import { LEGEND, UNK } from './cats.ts';
import type { Store } from './prefs.ts';

type Layer = (typeof LEGEND)[number];
const hiddenAtFirst = (layers: Layer[], phone: boolean): string[] =>
  layers.filter((c) => !(phone ? c.phone : c.on)).map((c) => c.key);

export const firstHidden = (phone: boolean): Set<string> => new Set(hiddenAtFirst(LEGEND, phone));
// Layers added after the legend was kept start the way a new player would see them, instead of all showing because
// they aren't in the kept list. null: nothing new.
export function withNewLayers(off: Set<string>, known: string[], phone: boolean): Set<string> | null {
  const added = LEGEND.filter((c) => !known.includes(c.key));
  if (!added.length) return null;
  return new Set([...off, ...hiddenAtFirst(added, phone)]);
}

export const everyLayer = (): string[] => [...LEGEND.map((c) => c.key), UNK];

const SPOILER_FREE = ['mystery', 'hideHints', 'hideLoot', 'hideQuests', 'hideArmor'];

// kept at once, so the next start is not a first one too
export function keepFirstStart(store: Store): void {
  if (!store.fresh) return;
  store.set('off', everyLayer());
  SPOILER_FREE.forEach((key) => store.set(key, true));
  store.set('qtargets', false);
}
