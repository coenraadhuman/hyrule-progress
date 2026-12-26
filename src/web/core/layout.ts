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

type Settle = (pulledDown: number) => void;
export const settleOf = (full: Signal<boolean>, close: () => void): Settle => (pulledDown) => {
  if (Math.abs(pulledDown) < PULL_PX) full.value = !full.value;
  else if (pulledDown < 0) full.value = true;
  else if (full.value) full.value = false;
  else close();
};
export const settleSheet = settleOf(sheetFull, () => { panelOpen.value = false; });

class Pull {
  private from: number | null = null;
  constructor(private handle: HTMLElement, private settle: Settle) {}
  private get box(): HTMLElement { return this.handle.parentElement as HTMLElement; }
  private show(px: number | null): void {
    this.box.classList.toggle('pulling', px !== null);
    if (px === null) this.box.style.removeProperty('--pull');
    else this.box.style.setProperty('--pull', `${px}px`);
  }
  down = (e: PointerEvent): void => {
    this.from = e.clientY;
    this.box.style.setProperty('--held', `${this.box.getBoundingClientRect().height}px`);
    this.handle.setPointerCapture?.(e.pointerId);
  };
  move = (e: PointerEvent): void => { if (this.from !== null) this.show(e.clientY - this.from); };
  end = (e: PointerEvent, settled: boolean): void => {
    if (this.from !== null && settled) this.settle(e.clientY - this.from);
    this.from = null;
    this.show(null);
  };
}
export function pullable(handle: HTMLElement, settle: Settle): void {
  const pull = new Pull(handle, settle);
  handle.addEventListener('pointerdown', pull.down);
  handle.addEventListener('pointermove', pull.move);
  handle.addEventListener('pointerup', (e) => pull.end(e, true));
  handle.addEventListener('pointercancel', (e) => pull.end(e, false));
  handle.addEventListener('click', (e) => { if (e.detail === 0) settle(0); });
}

export function closePanel(): void {
  if (drawer.value) panelOpen.value = false;
  else panelHidden.value = true;
}

export function closeDrawer(): void {
  if (sheet.value) sheetFull.value = false;
  else if (drawer.value) panelOpen.value = false;
}
