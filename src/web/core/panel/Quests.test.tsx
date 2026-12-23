import { beforeEach, expect, spyOn, test } from 'bun:test';
import { fireEvent, render, screen } from '@testing-library/preact';
import { commands } from '../commands.ts';
import { hideQuests, openQuest, progress, qmode, qopen, quests, search } from '../state.ts';
import type { Quest } from '../types.ts';
import { QuestSummary, Quests } from './Quests.tsx';

const P: [number, number, number] = [1, 2, 3];
const QUESTS: Quest[] = [
  { id: 'a', name: 'Climb High', category: 'main', giver: 'Elder', region: 'Hills', steps: [{ name: 's', text: 'Up', points: [P], goal: [P] }] },
  { id: 'b', name: 'Fish Tale', category: 'side', region: 'Lake', start: { points: [P], exact: true }, steps: [] },
];

beforeEach(() => {
  quests.value = QUESTS;
  progress.value = { slot: 1, mtime: 1, playtime: 1, done: {}, quests: { a: ['active', 's'], b: ['available', 'x'] } };
  qmode.value = 'all';
  qopen.value = { main: true, side: true };
  openQuest.value = null;
  search.value = '';
  hideQuests.value = false;
});

test('the list says when there is no quest list', () => {
  quests.value = null;
  render(<Quests />);

  expect(screen.getByText('quests.noData')).toBeTruthy();
});

test('the list groups the quests by category, each with its status', () => {
  render(<Quests />);

  const groups = [...document.querySelectorAll('details.qgroup')].map((d) => d.getAttribute('data-cat'));
  expect(groups).toEqual(['main', 'side']);
  expect(screen.getByText('Climb High').nextElementSibling?.textContent).toBe('qs.active');
  expect(screen.getByText('Elder · Hills')).toBeTruthy();
});

test('the list says when nothing is in the chosen status, or nothing matches the search', () => {
  qmode.value = 'done';
  const { rerender } = render(<Quests />);
  expect(screen.getByText('quests.none')).toBeTruthy();

  search.value = 'zzz';
  rerender(<Quests />);
  expect(screen.getByText('quests.noneSearch')).toBeTruthy();
});

test('the list keeps which groups are open', () => {
  render(<Quests />);
  const side = document.querySelector('details[data-cat=side]') as HTMLDetailsElement;

  side.open = false;
  fireEvent(side, new Event('toggle'));

  expect(qopen.value.side).toBe(false);
});

function renderWithAStepToShow() {
  const show = spyOn(commands, 'showQuest');
  progress.value = { slot: 1, mtime: 1, playtime: 1, done: {}, quests: { a: ['active', 's', null, 's'], b: ['available', 'x'] } };
  render(<Quests />);
  return show;
}

test('a card opens with a click, and shows the quest on the map from its buttons', () => {
  const show = renderWithAStepToShow();

  fireEvent.click(screen.getByText('Climb High'));
  expect(openQuest.value).toBe('a');
  fireEvent.click(screen.getByText('goto.step'));
  expect(show).toHaveBeenLastCalledWith('a', false);
  expect(openQuest.value).toBe('a');
  fireEvent.click(screen.getByText('Climb High'));
  expect(openQuest.value).toBeNull();
});

test('the summary counts active, done, ready and waiting quests', () => {
  render(<QuestSummary />);

  const numbers = [...document.querySelectorAll('.big b')].map((b) => b.textContent);
  expect(numbers).toEqual(['1', '0 / 2', '1', '0']);
});

test("a quest only the DLC adds says so, and the base game's say nothing of it", () => {
  quests.value = [{ ...QUESTS[0], dlc: true }, QUESTS[1]];
  render(<Quests />);

  const badges = [...document.querySelectorAll('.quest')].map((q) => q.querySelector('.badge')?.textContent ?? '');
  expect(badges).toEqual(['pop.dlc', '']);
});

test('with quests not started hidden, To Do says quests show here once you start them', () => {
  hideQuests.value = true;
  qmode.value = 'available';
  render(<Quests />);

  expect([screen.queryByText('Fish Tale'), !!screen.queryByText('quests.noneHidden')]).toEqual([null, true]);
});
