import { afterEach, beforeEach, expect, test } from 'bun:test';
import { fireEvent, render } from '@testing-library/preact';
import { drawer, sheet, sheetFull } from '../layout.ts';
import { panelHidden, panelOpen } from '../state.ts';
import { Header, SheetHandle } from './Header.tsx';

const closeButton = () => document.querySelector('#panel-close') as HTMLButtonElement;

test('as a drawer, the panel closes with ×', () => {
  drawer.value = true;
  render(<Header />);

  expect([closeButton().textContent, closeButton().getAttribute('aria-label')]).toEqual(['×', 'panel.close']);
});

test('beside the map, « hides the panel', () => {
  drawer.value = false;
  panelHidden.value = false;
  render(<Header />);

  fireEvent.click(closeButton());

  expect([closeButton().textContent, closeButton().getAttribute('aria-label'), panelHidden.value]).toEqual(['«', 'panel.hide', true]);
});

const handle = () => document.querySelector('.sheet-handle') as HTMLButtonElement;
function inPanel(): HTMLElement {
  const panel = document.createElement('div');
  panel.id = 'panel';
  document.body.append(panel);
  render(<SheetHandle />, { container: panel });
  return panel;
}

beforeEach(() => {
  document.getElementById('panel')?.remove();
  sheet.value = true;
  sheetFull.value = false;
  panelOpen.value = true;
});
afterEach(() => {
  sheet.value = false;
  panelOpen.value = false;
});

test('the panel beside the map or as a drawer has no handle: only a sheet is pulled', () => {
  sheet.value = false;
  inPanel();

  expect(handle()).toBeNull();
});

test('the sheet follows a finger pulling its handle, and settles where it was let go', () => {
  const panel = inPanel();

  fireEvent.pointerDown(handle(), { clientY: 500 });
  fireEvent.pointerMove(handle(), { clientY: 380 });
  const following = [panel.style.getPropertyValue('--pull'), panel.classList.contains('pulling')];
  fireEvent.pointerUp(handle(), { clientY: 380 });

  expect(following).toEqual(['-120px', true]);
  expect([sheetFull.value, panel.style.getPropertyValue('--pull'), panel.classList.contains('pulling')]).toEqual([true, '', false]);
});

test('a pull the browser takes over (a scroll, a call) leaves the sheet as it was', () => {
  const panel = inPanel();

  fireEvent.pointerDown(handle(), { clientY: 500 });
  fireEvent.pointerMove(handle(), { clientY: 300 });
  fireEvent.pointerCancel(handle(), { clientY: 300 });
  fireEvent.pointerUp(handle(), { clientY: 300 });

  expect([sheetFull.value, panel.style.getPropertyValue('--pull')]).toEqual([false, '']);
});

test('from the keyboard, the handle switches between half and whole', () => {
  inPanel();

  fireEvent.click(handle(), { detail: 0 });

  expect([sheetFull.value, handle().getAttribute('aria-label')]).toEqual([true, 'panel.resize']);
});
