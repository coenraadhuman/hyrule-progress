// A drawer on narrow, short and upright touch screens (a 320 px column left the map half the screen), a sheet on phones.
import { type Signal, signal } from '@preact/signals';
import { panelHidden, panelOpen } from './state.ts';

export const DRAWER_MEDIA = '(max-width: 760px), (max-height: 500px), (pointer: coarse) and (orientation: portrait)';
export const drawer = signal(false);
export const SHEET_MEDIA = '(max-width: 600px) and (orientation: portrait)';
export const sheet = signal(false);
export const sheetFull = signal(false);
export const COARSE_MEDIA = '(pointer: coarse)';
const coarse = signal(false);
const PULL_PX = 40;

interface Media {
  matches: boolean;
  addEventListener(type: 'change', listener: (e: { matches: boolean }) => void): void;
}

function follow(media: Media, shown: Signal<boolean>, turned = () => {}): void {
  shown.value = media.matches;
  media.addEventListener('change', (e) => {
    shown.value = e.matches;
    turned();
  });
}
const closeOnTurn = () => { panelOpen.value = false; };

export const followLayout = (media: Media): void => follow(media, drawer, closeOnTurn);
export const followSheet = (media: Media): void => follow(media, sheet, closeOnTurn);
export const followPointer = (media: Media): void => follow(media, coarse);

export const onFinger = (): boolean => coarse.value;

export function forFinger(key: string): string {
  return onFinger() ? `${key}Touch` : key;
}

export function togglePanel(): void {
  sheetFull.value = false;
  if (drawer.value) panelOpen.value = !panelOpen.value;
  else panelHidden.value = !panelHidden.value;
}

export function settleSheet(pulledDown: number): void {
  if (Math.abs(pulledDown) < PULL_PX) sheetFull.value = !sheetFull.value;
  else if (pulledDown < 0) sheetFull.value = true;
  else if (sheetFull.value) sheetFull.value = false;
  else panelOpen.value = false;
}

export function closePanel(): void {
  if (drawer.value) panelOpen.value = false;
  else panelHidden.value = true;
}

export function closeDrawer(): void {
  if (sheet.value) sheetFull.value = false;
  else if (drawer.value) panelOpen.value = false;
}
