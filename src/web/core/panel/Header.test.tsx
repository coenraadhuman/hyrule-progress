import { expect, test } from 'bun:test';
import { fireEvent, render } from '@testing-library/preact';
import { drawer } from '../layout.ts';
import { panelHidden } from '../state.ts';
import { Header } from './Header.tsx';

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
