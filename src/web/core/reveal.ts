// The map as uncovered as it is in the save: the game's blueprint wherever the tower that uncovers it isn't opened
// yet. Setup drew the blueprint tiles and a mask of what each tower uncovers (maptiles.py, meta.json `reveal`);
// map/reveal.ts lays the opened towers' masks over the map.
import { signal } from '@preact/signals';
import { CATS } from './cats.ts';
import { GAME } from './game.ts';
import { data, progress, reveal } from './state.ts';
import type { Place } from './types.ts';

// {layer: the towers with a mask of it}, from the tiles' meta.json: none when the tiles are older than the reveal
export const revealable = signal<Record<string, string[]>>({});

export const revealing = (layer: string): boolean => reveal.value && (revealable.value[layer]?.length ?? 0) > 0;

export function openedTowers(): string[] {
  const cat = CATS.find((c) => c.key === GAME.towers);
  if (!cat) return [];
  const done = progress.value?.done[cat.key] ?? [];
  const towers = (data.value?.[cat.data] ?? []) as Place[];
  return towers.filter((_, i) => done[i]).flatMap((t) => (t.internal_name ? [t.internal_name] : []));
}

export function toAlpha(px: Uint8ClampedArray): void {
  for (let i = 0; i < px.length; i += 4) {
    px[i + 3] = px[i];
    px[i] = px[i + 1] = px[i + 2] = 255;
  }
}
