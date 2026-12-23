// A drawer on narrow, short and upright touch screens (a 320 px column left the map half the screen); finger or mouse.
import { signal } from '@preact/signals';
import { panelHidden, panelOpen } from './state.ts';

export const DRAWER_MEDIA = '(max-width: 760px), (max-height: 500px), (pointer: coarse) and (orientation: portrait)';
export const drawer = signal(false);
export const COARSE_MEDIA = '(pointer: coarse)';
const coarse = signal(false);

interface Media {
  matches: boolean;
  addEventListener(type: 'change', listener: (e: { matches: boolean }) => void): void;
}

export function followLayout(media: Media): void {
  drawer.value = media.matches;
  media.addEventListener('change', (e) => {
    drawer.value = e.matches;
    panelOpen.value = false;
  });
}

export function followPointer(media: Media): void {
  coarse.value = media.matches;
  media.addEventListener('change', (e) => {
    coarse.value = e.matches;
  });
}

export const onFinger = (): boolean => coarse.value;

export function forFinger(key: string): string {
  return onFinger() ? `${key}Touch` : key;
}

export function togglePanel(): void {
  if (drawer.value) panelOpen.value = !panelOpen.value;
  else panelHidden.value = !panelHidden.value;
}

export function closePanel(): void {
  if (drawer.value) panelOpen.value = false;
  else panelHidden.value = true;
}

export function closeDrawer(): void {
  if (drawer.value) panelOpen.value = false;
}
