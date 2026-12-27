// My markers (https://github.com/phatnguyen-v1/botw-progress/issues/11): spots the player marks themselves, with a
// colour, an icon, a title and a note. Kept by the app (usermarkers.py, /api/markers) in markers.json; the page sends
// the whole list after each change. Shown on phones, changed there only when the PC allows it. Their own switch in
// the legend, apart from the other filters, Show all / Hide all and spoiler-free mode: they're the player's notes.
import { signal } from '@preact/signals';
import { getJSON, post } from './api.ts';
import { REMOTE } from './env.ts';
import { t, tMsg } from './i18n.ts';
import { persisted } from './state.ts';
import { toast } from './toast.ts';
import type { Mine } from './types.ts';

// the pickers' choices (usermarkers.py knows the same names)
export const MARKER_COLORS: Record<string, string> = {
  red: '#e05a4f', orange: '#ef9a3c', yellow: '#e8cf4a', green: '#5fbf5a', blue: '#4f9be0', purple: '#a874e6', white: '#e8e4d8',
};
const MARKER_DARK = new Set(['yellow', 'white']); // a dark glyph on these
export const fillOf = (color: string): string => MARKER_COLORS[color] ?? MARKER_COLORS.red;
export const inkOf = (color: string): string => (MARKER_DARK.has(color) ? '#1b1b1b' : '#fff');
const ring = (cx: number, cy: number, r: number) => `M${cx - r} ${cy}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0z`;
// Glyphs drawn for this app in a 32 x 32 box (filled paths); the question mark is a character.
export const MARKER_ICONS: Record<string, string | null> = {
  star: 'M16 5l3.4 7 7.6 1.1-5.5 5.4 1.3 7.6L16 22.5l-6.8 3.6 1.3-7.6L5 13.1l7.6-1.1z',
  mushroom: 'M5 17C5 10.5 10 6 16 6s11 4.5 11 11z M13 18.5h6v5.5a3 3 0 0 1-6 0z',
  plant: 'M15 15h2v12h-2z M16 17C10 17 6.5 13 6.5 7.5c6 0 9.5 3.5 9.5 9.5z M16 14c0-5 3.5-8.5 9.5-8.5 0 5-3.5 8.5-9.5 8.5z',
  animal: `${ring(9, 14.5, 2.6)}${ring(13, 9.5, 2.6)}${ring(19, 9.5, 2.6)}${ring(23, 14.5, 2.6)}`
    + ' M16 16c-4 0-8 4-8 7.5 0 2 1.5 3.5 3.5 3.5 1.8 0 3-1 4.5-1s2.7 1 4.5 1c2 0 3.5-1.5 3.5-3.5 0-3.5-4-7.5-8-7.5z',
  ore: 'M10 7h12l5 6-11 14L5 13z',
  chest: 'M6 14.5h20V25a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1z M6 13a10 6.5 0 0 1 20 0z',
  weapon: 'M24 5h3v3L15.5 19.5l-3-3z M8 15l9 9-1.5 1.5-9-9z M11 20l1.5 1.5L7 27l-1.5-1.5z',
  question: null,
};

export const mine = signal<Mine[]>([]);
export const mineOff = persisted('mineOff', false);
// Add a marker (the legend's button): the next click on the map places it. Esc or the button again cancels.
export const placing = signal(false);
// Adding and editing: always on the PC; in the network view only when the PC allows it (/api/ping).
export const mineEdit = signal(!REMOTE);

export const mineName = (mk: Mine): string => mk.title || t('mine.untitled');
export const newMine = (x: number, z: number): Mine => ({
  id: `m${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`, x, y: null, z, color: 'red', icon: 'star', title: '', note: '',
});

export async function saveMine(list: Mine[]): Promise<void> {
  try {
    mine.value = (await post<{ markers: Mine[] }>('/api/markers', { markers: list })).markers;
  } catch (e) {
    toast(t('mine.saveFailed', { error: tMsg((e as Error).message) }));
  }
}
export const askMarkers = (): Promise<Mine[]> =>
  getJSON<{ markers?: Mine[] }>('/api/markers').then((r) => r.markers ?? [], () => []);
export async function loadMine(markers = askMarkers()): Promise<void> {
  if (REMOTE) mineEdit.value = await getJSON<{ markers?: boolean }>('/api/ping').then((p) => !!p.markers, () => false);
  mine.value = await markers;
}
