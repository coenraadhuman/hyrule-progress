import { afterEach, expect, test } from 'bun:test';
import { act, render } from '@testing-library/preact';
import { tab } from '../state.ts';
import { TabSections } from './Tabs.tsx';

const built = () => [...document.querySelectorAll('section[id]')].map((s) => s.id);

afterEach(() => {
  tab.value = 'map';
});

test('only the open tab is built, so the page opens without the lists nobody is looking at', () => {
  tab.value = 'map';
  render(<TabSections />);

  expect(built()).toEqual(['summary', 'legend']);
});

test('switching tabs builds the new tab and drops the old one', () => {
  render(<TabSections />);

  act(() => {
    tab.value = 'quests';
  });
  expect(built()).toEqual(['qsummary', 'quests']);
  act(() => {
    tab.value = 'outfits';
  });
  expect(built()).toEqual(['osummary', 'outfits']);
});

test('a tab the page no longer has shows the map tab', () => {
  tab.value = 'gone';
  render(<TabSections />);

  expect(built()).toEqual(['summary', 'legend']);
});
