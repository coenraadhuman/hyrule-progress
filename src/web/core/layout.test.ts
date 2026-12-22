import { beforeEach, expect, test } from 'bun:test';
import { closeDrawer, closePanel, drawer, followLayout, followPointer, forFinger, togglePanel } from './layout.ts';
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
