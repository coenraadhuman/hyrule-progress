import { beforeEach, expect, test } from 'bun:test';
import { fireEvent, render, screen } from '@testing-library/preact';
import { NAMES, UNK } from '../cats.ts';
import { mine, mineEdit, mineOff, placing } from '../mine.ts';
import { revealable, uncovered } from '../reveal.ts';
import { data, hidden, hideHints, hideLoot, mystery, progress, qsecrets, quests, reveal } from '../state.ts';
import { Legend } from './Legend.tsx';
import { useFinger, useMouse } from '../../test/pointer.ts';

const at = { x: 0, y: 0, z: 0 };
const row = (label: string) => screen.getByText(label).closest('button') as HTMLButtonElement;

beforeEach(() => {
  useMouse();
  reveal.value = true;
  revealable.value = {};
  quests.value = [];
  qsecrets.value = false;
  hideHints.value = false;
  uncovered.value = {};
});

beforeEach(() => {
  data.value = { gems: [{ position: at }, { position: at }], camps: [{ position: at }], beasts: [{ position: at }], wells: [] };
  progress.value = { slot: 1, mtime: 1, playtime: 1, done: { gem: [1, 1], camp: [0] }, found: { camp: [1] } };
  hidden.value = new Set(['camp']);
  mystery.value = false;
  mine.value = [];
  mineOff.value = false;
  mineEdit.value = true;
  placing.value = false;
  hideLoot.value = false;
});

test("a layer shows how many are done, and that it's complete", () => {
  render(<Legend />);

  expect(row('cat.gem').textContent).toContain('2 / 2');
  expect(row('cat.gem').classList.contains('complete')).toBe(true);
  expect(row('cat.beast').textContent).toContain('1');
  expect(row('cat.beast').querySelector('.bar')).toBeNull();
});

test('a layer is shown or hidden with a click', () => {
  render(<Legend />);

  expect(row('cat.camp').classList.contains('off')).toBe(true);
  fireEvent.click(row('cat.camp'));
  fireEvent.click(row('cat.gem'));
  fireEvent.click(row('legend.names'));

  expect([...hidden.value].sort()).toEqual(['gem', NAMES].sort());
});

test('a layer stands under its group, the place names first among the places', () => {
  render(<Legend />);

  const headings = [...document.querySelectorAll('h2')].map((h) => h.textContent);
  expect(headings).toEqual(['legend.spoilers', 'group.finds', 'group.places', 'group.foes', 'group.services', 'group.finds', 'mine.group']);
  expect(screen.getByText('group.places').nextElementSibling?.textContent).toContain('legend.names');
});

test('spoiler-free mode, switched on, shows one row for everything not found yet', () => {
  render(<Legend />);

  fireEvent.click(screen.getByLabelText('mystery.toggle'));

  expect(mystery.value).toBe(true);
  expect(row('mystery.label').textContent).toContain('1'); // the beast: the gems are done, the camp found
  fireEvent.click(row('mystery.label'));
  expect(hidden.value.has(UNK)).toBe(true);
});

test('the undiscovered row needs no note under it: the switch and its hint say what the ? is', () => {
  mystery.value = true;
  render(<Legend />);

  expect(screen.queryByText('mystery.note')).toBeNull();
});

test('your own markers have their own switch and an add button that places the next click', () => {
  mine.value = [{ id: 'm', x: 0, y: null, z: 0, color: 'red', icon: 'star', title: 'A', note: '' }];
  render(<Legend />);

  fireEvent.click(row('mine.legend'));
  fireEvent.click(row('mine.add'));

  expect([mineOff.value, placing.value]).toEqual([true, true]);
  expect(screen.getByText('mine.place')).toBeTruthy();
});

test('your own markers say how to add one while there are none', () => {
  render(<Legend />);

  expect(screen.getByText('mine.addHint')).toBeTruthy();
});

test('on a touch screen, placing a marker says to tap the map, with no Esc to cancel', () => {
  useFinger();
  placing.value = true;
  render(<Legend />);

  expect(screen.getByText('mine.placeTouch')).toBeTruthy();
});

test('on a touch screen, the hint says to hold a finger on the map instead of right-clicking', () => {
  useFinger();
  render(<Legend />);

  expect(screen.getByText('mine.addHintTouch')).toBeTruthy();
});

test('your own markers have no add button where they cannot be changed', () => {
  mineEdit.value = false;
  render(<Legend />);

  expect(screen.queryByText('mine.add')).toBeNull();
});

test('the spoiler settings open the legend, under a heading of their own', () => {
  render(<Legend />);
  const heading = document.querySelector('h2');

  expect(heading?.textContent).toBe('legend.spoilers');
  expect(heading?.nextElementSibling?.querySelector('#mystery')).toBeTruthy();
});

test('the undiscovered count leaves out what lies where the towers have not uncovered the map', () => {
  mystery.value = true;
  revealable.value = { surface: ['Tower01'] };
  render(<Legend />);

  expect(row('mystery.label').textContent).toContain('0');
});

test('the undiscovered count keeps back a finale the map keeps back', () => {
  mystery.value = true;
  data.value = { ...data.value, memories: [{ position: at }, { position: at, last: true }] };
  render(<Legend />);

  expect(row('mystery.label').textContent).toContain('2'); // the beast and the first memory
});

test('with loot hidden, a telling kind has no row: the row it looks like counts it, so switching rows tells nothing', () => {
  hideLoot.value = true;
  data.value = { ...data.value, crates: [{ position: at }] };
  render(<Legend />);

  expect([screen.queryAllByText('cat.crate').length, row('cat.gem').textContent]).toEqual([0, 'cat.gem2 / 3']);
  expect(row('cat.gem').classList.contains('complete')).toBe(false);
});
