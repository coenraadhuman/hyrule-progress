// What the app pushes (push.ts) into the page's state: the save slots and the progress in the one chosen.
import { signal } from '@preact/signals';
import { locale, t } from './i18n.ts';
import { progress, slot, status } from './state.ts';
import type { Progress } from './types.ts';

export interface SlotInfo {
  slot: number;
  playtime: number;
  mtime: number;
  error?: string;
}
export interface Slots {
  latest: number | null;
  slots: SlotInfo[];
}
export const slots = signal<Slots>({ latest: null, slots: [] });

export function applySlots(s: Slots): void {
  slots.value = s;
  const known = s.slots.some((x) => String(x.slot) === slot.value && !x.error);
  if (slot.value !== 'latest' && !known) slot.value = 'latest'; // (its save is gone)
}

export function applyProgress(p: Progress): void {
  const now = progress.value;
  if (!now || p.slot !== now.slot || p.mtime !== now.mtime) progress.value = p; // (sent again on reconnecting)
  status.value = { text: t('status.live', { n: p.slot, time: new Date(p.mtime * 1000).toLocaleTimeString(locale()) }), cls: 'live' };
}
