// The legend's layers a player starts with hidden, the way a new player would see them: most are on, the ~1,200
// treasure chests are off; a phone (the network view) starts with even fewer.
import { LEGEND } from './cats.ts';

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
