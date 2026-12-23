// Hide Loot, a spoiler-free setting: what an unopened chest holds and what a monster carries or drops, until you have
// opened or beaten it. An armor chest's own icon would tell, so till then it looks like any chest (game.ts looksLike).
import { CATS, stackNote } from './cats.ts';
import type { Cat } from './game.ts';
import { hideLoot } from './state.ts';
import type { Place } from './types.ts';

export const lootShown = (done: boolean): boolean => done || !hideLoot.value;

export const lootNote = (o: Place, done: boolean): string =>
  stackNote(lootShown(done) ? o : { ...o, drop: undefined, display_name: undefined });

export function seenAs(cat: Cat, done: boolean): Cat {
  if (lootShown(done) || !cat.looksLike) return cat;
  return CATS.find((c) => c.key === cat.looksLike) ?? cat;
}
