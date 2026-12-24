import { beforeEach, expect, mock, test } from 'bun:test';
import { fireEvent, render, screen } from '@testing-library/preact';
import { commands } from '../commands.ts';
import { revealable } from '../reveal.ts';
import { data, mystery, progress, tab } from '../state.ts';
import type { MapData } from '../types.ts';
import { Search } from './Search.tsx';

const at = { x: 0, y: 1, z: 0 };
let shown: [string, number][] = [];

beforeEach(() => {
  data.value = { camps: [{ display_name: 'Old Mill', position: at }], beacons: [{ display_name: 'Mill Tower', position: at }] } as unknown as MapData;
  progress.value = { slot: 0, mtime: 0, playtime: 0, done: {} };
  mystery.value = false;
  revealable.value = {};
  tab.value = 'map';
  shown = [];
  commands.showPlace = mock((key: string, i: number) => { shown.push([key, i]); });
});

const typeIn = (text: string) => {
  const box = screen.getByPlaceholderText('search.map');
  fireEvent.input(box, { target: { value: text } });
  return box;
};
const hitNames = () => [...document.querySelectorAll('#search-hits .hit .name')].map((e) => e.textContent);

test('typing on the map tab lists the places with that name, and what kind each is', () => {
  render(<Search />);

  typeIn('mill');

  expect(hitNames()).toEqual(['Mill Tower', 'Old Mill']);
  expect(document.querySelector('#search-hits .hit .kind')?.textContent).toContain('cat.beacon');
});

test('a click on a place shows it on the map and empties the search', () => {
  render(<Search />);
  const box = typeIn('mill') as HTMLInputElement;

  fireEvent.click(screen.getByText('Old Mill'));

  expect(shown).toEqual([['camp', 0]]);
  expect([box.value, hitNames()]).toEqual(['', []]);
});

test('the arrow keys pick a place, from the first down, and Enter shows it', () => {
  render(<Search />);
  const box = typeIn('mill');

  fireEvent.keyDown(box, { key: 'ArrowDown' });
  fireEvent.keyDown(box, { key: 'ArrowDown' });
  fireEvent.keyDown(box, { key: 'Enter' });

  expect(shown).toEqual([['camp', 0]]);
});

test('Enter shows the first place, Escape closes the list', () => {
  render(<Search />);
  const box = typeIn('mill');

  fireEvent.keyDown(box, { key: 'Escape' });
  expect(hitNames()).toEqual([]);

  typeIn('tower');
  fireEvent.keyDown(box, { key: 'Enter' });
  expect(shown).toEqual([['beacon', 0]]);
});

test('says when no place has that name', () => {
  render(<Search />);

  typeIn('nowhere');

  expect(screen.getByText('search.none')).toBeTruthy();
});

test('on the quests tab the search filters the list instead: no places listed', () => {
  tab.value = 'quests';
  render(<Search />);

  fireEvent.input(document.querySelector('#search') as HTMLInputElement, { target: { value: 'mill' } });

  expect(document.querySelector('#search-hits')).toBeNull();
});
