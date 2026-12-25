// Hide Loot: what an unopened chest holds and what a monster carries or drops, till opened or beaten. An armor chest
// looks like any chest (game.ts looksLike), and the legend counts and switches it with them: its own row would tell.
import { CATS, stackNote } from './cats.ts';
import type { Cat } from './game.ts';
import { hideLoot } from './state.ts';
import type { Place } from './types.ts';

export const lootShown = (done: boolean): boolean => done || !hideLoot.value;

export const lootNote = (o: Place, done: boolean): string =>
  stackNote(lootShown(done) ? o : { ...o, drop: undefined, display_name: undefined });

const lookalike = (cat: Cat): Cat | undefined =>
  (hideLoot.value && cat.looksLike ? CATS.find((c) => c.key === cat.looksLike) : undefined);

export const seenAs = (cat: Cat, done: boolean): Cat => (done ? cat : (lookalike(cat) ?? cat));

export const switchOf = (cat: Cat): string => (lookalike(cat) ?? cat).key;

export const rowOf = (cat: Cat): Cat[] => (switchOf(cat) === cat.key ? CATS.filter((c) => switchOf(c) === cat.key) : []);
