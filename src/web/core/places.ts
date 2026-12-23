// The search on the map tab: the places worth going to (a category's `find`) whose name has what is typed, for the
// list under the search box. Picking one shows it on the map (commands.showPlace).
import { CATS, layerOfPlace, placesOf } from './cats.ts';
import type { Cat } from './game.ts';
import { placeName } from './hints.ts';
import { beyondTowers } from './reveal.ts';
import { data, mystery, progress } from './state.ts';

export interface PlaceHit {
  cat: Cat;
  i: number; // its place in the category's list
  name: string;
  layer: string;
}
export const MIN_LETTERS = 2;
const MOST = 8;

// a ? never matches: typing "Korok" would show which ones are Koroks
function isSecret(cat: Cat, i: number): boolean {
  if (!mystery.value || cat.service) return false;
  const p = progress.value;
  return !p?.done[cat.key]?.[i] && !p?.found?.[cat.key]?.[i];
}
function hitsOf(cat: Cat): PlaceHit[] {
  return placesOf(data.value, cat).flatMap((o, i) =>
    isSecret(cat, i) || beyondTowers(cat.key, i, o) ? [] : [{ cat, i, name: placeName(cat, o), layer: layerOfPlace(o) }]);
}
// the name starts with it, then a word in it does, then it is anywhere in it; none: -1
function rankOf(name: string, q: string): number {
  const at = name.toLowerCase().indexOf(q);
  if (at < 0) return -1;
  return at === 0 ? 0 : name[at - 1] === ' ' ? 1 : 2;
}

export function findPlaces(typed: string): PlaceHit[] {
  const q = typed.trim().toLowerCase();
  if (q.length < MIN_LETTERS) return [];
  const ranked = CATS.filter((c) => c.find).flatMap(hitsOf)
    .map((h) => ({ h, rank: rankOf(h.name, q) }))
    .filter((r) => r.rank >= 0);
  ranked.sort((a, b) => a.rank - b.rank || a.h.name.localeCompare(b.h.name));
  return ranked.slice(0, MOST).map((r) => r.h);
}
