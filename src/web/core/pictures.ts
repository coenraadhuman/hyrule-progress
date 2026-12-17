// A marker's picture, taken from the player's own game files at setup (core/pictures.py): a boss's Compendium photo,
// or what a chest holds. Shown on the left of its popup on the map (map/WithPicture.tsx).
import { signal } from '@preact/signals';
import { getJSON } from './api.ts';
import { ASSETS } from './game.ts';
import type { Place } from './types.ts';

interface Taken {
  pictures: Record<string, string>; // what a marker asks for (a chest's contents, else its kind): its picture
  built?: number;
}
const taken = signal<Taken | null>(null);

export function pictureOf(o: Place): string | null {
  const picture = taken.value?.pictures[o.drop || o.actor || ''];
  return picture ? `${ASSETS}/pictures/${encodeURIComponent(picture)}.webp?v=${taken.value?.built ?? 0}` : null;
}

export async function loadPictures(): Promise<void> {
  taken.value = await getJSON<Taken>(`${ASSETS}/pictures/meta.json`).catch(() => null); // none: an older setup
}
