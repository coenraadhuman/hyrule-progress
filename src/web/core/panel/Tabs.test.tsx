import { afterEach, beforeEach, expect, test } from 'bun:test';
import { act, render } from '@testing-library/preact';
import { data, outfits, progress, quests, tab } from '../state.ts';
import { TabSections } from './Tabs.tsx';

const built = (inside: Element) => [...inside.querySelectorAll('section[id]')].map((s) => s.id);

beforeEach(() => {
  [data.value, progress.value, quests.value, outfits.value] = [null, null, null, null]; // not other files' made-up lists
});
afterEach(() => {
  tab.value = 'map';
});

test('only the open tab is built, so the page opens without the lists nobody is looking at', () => {
  tab.value = 'map';
  const { container } = render(<TabSections />);

  expect(built(container)).toEqual(['summary', 'legend']);
});

test('switching tabs builds the new tab and drops the old one', () => {
  const { container } = render(<TabSections />);

  act(() => {
    tab.value = 'quests';
  });
  expect(built(container)).toEqual(['qsummary', 'quests']);
  act(() => {
    tab.value = 'outfits';
  });
  expect(built(container)).toEqual(['osummary', 'outfits']);
});

test('a tab the page no longer has shows the map tab', () => {
  tab.value = 'gone';
  const { container } = render(<TabSections />);

  expect(built(container)).toEqual(['summary', 'legend']);
});
