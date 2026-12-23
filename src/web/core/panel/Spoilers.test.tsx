import { beforeEach, expect, test } from 'bun:test';
import { fireEvent, render, screen } from '@testing-library/preact';
import { revealable } from '../reveal.ts';
import { hideArmor, hideHints, hideLoot, hideQuests, outfits, qsecrets, quests, reveal } from '../state.ts';
import type { Quest } from '../types.ts';
import { ArmorSpoilers, MapSpoilers, QuestSpoilers } from './Spoilers.tsx';
import { useFinger, useMouse } from '../../test/pointer.ts';

const at = { x: 0, y: 0, z: 0 };

beforeEach(() => {
  useMouse();
  reveal.value = true;
  revealable.value = {};
  quests.value = [];
  qsecrets.value = false;
  hideHints.value = false;
  [hideLoot, hideQuests, hideArmor].forEach((v) => { v.value = false; });
  outfits.value = [];
});

const withGoals = [{ steps: [{ goal: [at] }] }] as unknown as Quest[];

test('the map can show what your towers have not uncovered yet as the blueprint, or all of it', () => {
  revealable.value = { surface: ['Tower01'] };
  render(<MapSpoilers />);
  const toggle = screen.getByLabelText('reveal.toggle') as HTMLInputElement;

  expect(toggle.checked).toBe(true);
  fireEvent.click(toggle);

  expect(reveal.value).toBe(false);
});

test('with tiles drawn before the towers were, there is no such setting', () => {
  render(<MapSpoilers />);

  expect(screen.queryByLabelText('reveal.toggle')).toBeNull();
});

test('on a touch screen, where no tooltip shows, the spoiler-free and map settings say what they do under them', () => {
  useFinger();
  revealable.value = { surface: ['Tower01'] };
  render(<MapSpoilers />);

  expect([screen.queryByText('mystery.hint'), screen.queryByText('reveal.hint')].every(Boolean)).toBe(true);
});

test('with a mouse, what those settings do stays in their tooltip, keeping the legend short', () => {
  revealable.value = { surface: ['Tower01'] };
  render(<MapSpoilers />);

  expect([screen.queryByText('mystery.hint'), screen.queryByText('reveal.hint')]).toEqual([null, null]);
});

test('Hide Hidden Quest Goals is ticked while they are hidden, and unticked shows them, where the quests have such goals', () => {
  quests.value = withGoals;
  render(<QuestSpoilers />);
  const box = screen.getByLabelText('quests.secrets') as HTMLInputElement;

  expect(box.checked).toBe(true);
  fireEvent.click(box);
  expect(qsecrets.value).toBe(true);
});

test('with no hidden quest goals there is no such switch', () => {
  render(<QuestSpoilers />);

  expect(screen.queryByLabelText('quests.secrets')).toBeNull();
});

test('the map tab has the map\'s own spoiler-free switches: Hide Hints and Hide Loot, and none for quests or armor', () => {
  quests.value = withGoals;
  render(<MapSpoilers />);

  ['hints.toggle', 'loot.toggle'].forEach((words) => fireEvent.click(screen.getByLabelText(words)));

  expect([hideHints.value, hideLoot.value]).toEqual([true, true]);
  expect(['quests.secrets', 'notStarted.toggle', 'armor.toggle'].map((w) => screen.queryByLabelText(w))).toEqual([null, null, null]);
});

test('the Quests tab has its own Spoiler-Free section, with Hide Quests Not Started', () => {
  render(<QuestSpoilers />);

  fireEvent.click(screen.getByLabelText('notStarted.toggle'));

  expect([screen.queryByText('legend.spoilers'), hideQuests.value]).toEqual([expect.anything(), true]);
});

test("the Armor tab has its own Spoiler-Free section, with Hide Armor You Don't Have", () => {
  render(<ArmorSpoilers />);

  fireEvent.click(screen.getByLabelText('armor.toggle'));

  expect([screen.queryByText('legend.spoilers'), hideArmor.value]).toEqual([expect.anything(), true]);
});

test('a game with no quest or armor list has no Spoiler-Free section in those tabs', () => {
  quests.value = null;
  outfits.value = null;
  const { container } = render(<><QuestSpoilers /><ArmorSpoilers /></>);

  expect(container.innerHTML).toBe('');
});
