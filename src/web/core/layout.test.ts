import { beforeEach, expect, test } from 'bun:test';
import { signal } from '@preact/signals';
import { closeDrawer, closePanel, drawer, followLayout, followPointer, followSheet, forFinger, pullable, settleOf, settleSheet, sheet, sheetFull, togglePanel } from './layout.ts';
import { panelHidden, panelOpen } from './state.ts';

class TurningScreen {
  private changed: (e: { matches: boolean }) => void = () => {};
  constructor(public matches: boolean) {}
  addEventListener(_type: 'change', listener: (e: { matches: boolean }) => void): void {
    this.changed = listener;
  }
  turn(matches: boolean): void {
    this.matches = matches;
    this.changed({ matches });
  }
}

beforeEach(() => {
  followPointer(new TurningScreen(false));
  followSheet(new TurningScreen(false));
  panelOpen.value = false;
  panelHidden.value = false;
});

test('a narrow, short or upright touch screen shows the panel as a drawer over the map; others beside it', () => {
  const screen = new TurningScreen(true);
  followLayout(screen);
  const onPhone = drawer.value;
  screen.turn(false);

  expect([onPhone, drawer.value]).toEqual([true, false]);
});

test('turning the screen closes an open drawer', () => {
  const screen = new TurningScreen(true);
  followLayout(screen);
  panelOpen.value = true;

  screen.turn(false);

  expect(panelOpen.value).toBe(false);
});

test('as a drawer, the panel button opens and closes it', () => {
  followLayout(new TurningScreen(true));

  togglePanel();
  const opened = panelOpen.value;
  closePanel();

  expect([opened, panelOpen.value, panelHidden.value]).toEqual([true, false, false]);
});

test('beside the map, the panel can be hidden and shown again', () => {
  followLayout(new TurningScreen(false));

  closePanel();
  const hidden = panelHidden.value;
  togglePanel();

  expect([hidden, panelHidden.value, panelOpen.value]).toEqual([true, false, false]);
});

test('going to a place on the map closes the drawer, but leaves the panel beside the map as it is', () => {
  followLayout(new TurningScreen(true));
  panelOpen.value = true;
  closeDrawer();
  const drawerAfter = panelOpen.value;
  followLayout(new TurningScreen(false));

  closeDrawer();

  expect([drawerAfter, panelHidden.value]).toEqual([false, false]);
});

test('a touch screen is told apart from a mouse, also when one is plugged in or out', () => {
  const screen = new TurningScreen(true);
  followPointer(screen);
  const touch = forFinger('legend.hint');
  screen.turn(false);

  expect([touch, forFinger('legend.hint')]).toEqual(['legend.hintTouch', 'legend.hint']);
});

test('words that say click have their own for a finger on a touch screen', () => {
  const mouse = forFinger('legend.hint');
  followPointer(new TurningScreen(true));

  expect([mouse, forFinger('legend.hint')]).toEqual(['legend.hint', 'legend.hintTouch']);
});

const PULL_PX = 40;
function openSheet(): void {
  followLayout(new TurningScreen(true));
  followSheet(new TurningScreen(true));
  togglePanel();
}

test('a phone held upright shows the panel as a sheet from the bottom, and turning it closes the sheet', () => {
  const screen = new TurningScreen(true);
  followSheet(screen);
  panelOpen.value = true;
  const upright = sheet.value;

  screen.turn(false);

  expect([upright, sheet.value, panelOpen.value]).toEqual([true, false, false]);
});

test('the sheet opens at half height, leaving the map above it in use, also after it was pulled up whole', () => {
  openSheet();
  sheetFull.value = true;
  togglePanel();

  togglePanel();

  expect([panelOpen.value, sheetFull.value]).toEqual([true, false]);
});

test("pulling the sheet's handle up shows the whole panel; pulling it down halves it, and then closes it", () => {
  openSheet();

  settleSheet(-PULL_PX);
  const up = sheetFull.value;
  settleSheet(PULL_PX);
  const halved = [panelOpen.value, sheetFull.value];
  settleSheet(PULL_PX);

  expect([up, halved, panelOpen.value]).toEqual([true, [true, false], false]);
});

test("a tap on the sheet's handle, or a pull too short to mean one, switches between half and whole", () => {
  openSheet();

  settleSheet(0);
  const tapped = sheetFull.value;
  settleSheet(PULL_PX - 1);

  expect([tapped, sheetFull.value, panelOpen.value]).toEqual([true, false, true]);
});

test('going to a place on the map halves the sheet instead of closing it, so the place shows above it', () => {
  openSheet();
  sheetFull.value = true;

  closeDrawer();

  expect([panelOpen.value, sheetFull.value]).toEqual([true, false]);
});

test('a popup sheet settles as the panel does, and closes its own way when pulled down from half', () => {
  const full = signal(false);
  let closed = false;
  const settle = settleOf(full, () => { closed = true; });

  settle(-PULL_PX);
  const up = full.value;
  settle(PULL_PX);
  settle(PULL_PX);

  expect([up, full.value, closed]).toEqual([true, false, true]);
});

function pulled(settle: (px: number) => void): [HTMLElement, HTMLElement] {
  const box = document.createElement('div');
  const handle = box.appendChild(document.createElement('button'));
  pullable(handle, settle);
  handle.dispatchEvent(new PointerEvent('pointerdown', { clientY: 500 }));
  handle.dispatchEvent(new PointerEvent('pointermove', { clientY: 560 }));
  return [box, handle];
}

test('a pulled handle tells its sheet how tall it was and how far it is pulled', () => {
  const [box] = pulled(() => {});

  expect([box.style.getPropertyValue('--held'), box.style.getPropertyValue('--pull'), box.classList.contains('pulling')]).toEqual(['0px', '60px', true]);
});

test('a handle let go settles its sheet by how far it was pulled; from the keyboard, by none', () => {
  const settled: number[] = [];
  const [box, handle] = pulled((px) => settled.push(px));

  handle.dispatchEvent(new PointerEvent('pointerup', { clientY: 560 }));
  handle.dispatchEvent(new MouseEvent('click', { detail: 0 }));

  expect([settled, box.classList.contains('pulling'), box.style.getPropertyValue('--pull')]).toEqual([[60, 0], false, '']);
});
