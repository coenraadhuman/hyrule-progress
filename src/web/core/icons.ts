// A marker's icon: the one taken from the player's own game files at setup (build_icons.py), else the app's own SVG.
import { signal } from '@preact/signals';
import { getJSON } from './api.ts';
import { ASSETS } from './game.ts';

export const gameIcons = signal<Set<string> | null>(null);
const iconStamp = signal(0); // ?v=: a new address after a rebuild, so the browser doesn't keep old cached icons

export const iconSrc = (name: string): string =>
  gameIcons.value?.has(name) ? `${ASSETS}/gameicons/${name}.png?v=${iconStamp.value}` : `/icons/${name}.svg`;

export async function loadIcons(): Promise<void> {
  try {
    const m = await getJSON<{ icons: string[]; built?: number }>(`${ASSETS}/gameicons/meta.json`);
    iconStamp.value = m.built ?? 0;
    gameIcons.value = new Set(m.icons);
  } catch {
    gameIcons.value = null; // not built (an older setup): the app's own
  }
}
