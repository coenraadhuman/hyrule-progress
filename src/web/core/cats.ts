// The shown game's marker categories (game.ts cats), named in the game text's language when shown.
import { type Cat, GAME } from './game.ts';
import { t, tData } from './i18n.ts';
import type { MapData, Place } from './types.ts';

export const CATS = GAME.cats;
// Not a marker layer, but switched on and off in the legend the same way (its key in the hidden set): place names
export const NAMES = 'names';
// In spoiler-free mode all ? markers are shown or hidden together, under this key: one filter per category would tell
// which ? is a Korok and which a chest. The category filters then only apply to what's found.
export const UNK = 'undiscovered';
export const LEGEND: Pick<Cat, 'key' | 'on' | 'phone' | 'added'>[] = [...CATS, { key: NAMES, on: true, phone: true }];

export const label = (cat: Cat): string => t(`cat.${cat.key}`);
export const groupLabel = (cat: Cat): string => t(`group.${cat.group}`);
// one of a kind, for markers without a name of their own (Korok seed: Lift the rock, ...)
export const oneOf = (cat: Cat): string => (GAME.singular.includes(cat.key) ? t(`one.${cat.key}`) : label(cat));

// what "done" means for a category (default: Done / Not yet)
export function doneWords(cat: Cat): [string, string] {
  const key = GAME.doneAs[cat.key] ?? cat.key;
  return GAME.doneWords.includes(key) ? [t(`done.${key}.yes`), t(`done.${key}.no`)] : [t('done.yes'), t('done.no')];
}

export function objName(cat: Cat, o: Place): string {
  if (o.drop) return oneOf(cat); // chests: named by what's inside, in the popup
  // memories and monuments: numbered in the game's order (the album's, the monuments' own)
  if (o.number) return t('name.numbered', { n: o.number, name: o.display_name || oneOf(cat) });
  if (o.display_name) return tData(o.display_name);
  return o.type ? t('name.typed', { name: oneOf(cat), type: tData(o.type) }) : oneOf(cat);
}

// what tells a marker apart from another of its kind in the same spot: a chest's contents, else its height
export const stackNote = (o: Place): string =>
  o.drop ? o.display_name || o.drop : t('stack.height', { h: Math.round(o.position.y) });

export const placesOf = (data: MapData | null, cat: Cat): Place[] => (data?.[cat.data] as Place[] | undefined) ?? [];
export const layerOfPlace = (o: Place): string => o.layer ?? GAME.layerOf(o.position.y);

// a finale (the 13th memory) is the one the others lead to: kept back until they're all done, as in the game
export const finaleWaits = (cat: Cat, places: Place[], done: unknown[]): boolean =>
  !!cat.finale && !places.every((o, i) => o.last || done[i]);
