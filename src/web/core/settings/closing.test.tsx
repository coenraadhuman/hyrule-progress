import { beforeEach, expect, test } from 'bun:test';
import { fireEvent, render } from '@testing-library/preact';
import { useEscapeClosesSettings, useOutsideClickCloses } from './closing.ts';
import { firstRun, setupOpen } from './setup.ts';

function Dialog() {
  useEscapeClosesSettings();
  return <div id="outside" {...useOutsideClickCloses()}><div id="inside" /></div>;
}

function clickFrom(start: string, end: string): void {
  fireEvent.mouseDown(document.querySelector(start) as Element);
  fireEvent.click(document.querySelector(end) as Element);
}

beforeEach(() => {
  setupOpen.value = true;
  firstRun.value = false;
  render(<Dialog />);
});

test('Settings closes with a click outside it, not inside', () => {
  clickFrom('#inside', '#inside');
  const openAfterInside = setupOpen.value;
  clickFrom('#outside', '#outside');

  expect([openAfterInside, setupOpen.value]).toEqual([true, false]);
});

test('a press inside Settings let go outside it, as when selecting a path, leaves it open', () => {
  clickFrom('#inside', '#outside');

  expect(setupOpen.value).toBe(true);
});

test('Settings closes with Escape', () => {
  fireEvent.keyDown(window, { key: 'Escape' });

  expect(setupOpen.value).toBe(false);
});

test('the first setup stays open until a game is set up: neither Escape nor a click outside closes it', () => {
  firstRun.value = true;

  fireEvent.keyDown(window, { key: 'Escape' });
  clickFrom('#outside', '#outside');

  expect(setupOpen.value).toBe(true);
});
