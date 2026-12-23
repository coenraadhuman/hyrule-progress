import { beforeEach, expect, test } from 'bun:test';
import { render, screen } from '@testing-library/preact';
import { quests } from '../state.ts';
import type { Quest } from '../types.ts';
import { PanelFoot } from './PanelFoot.tsx';
import { useFinger, useMouse } from '../../test/pointer.ts';

beforeEach(() => {
  useMouse();
});

test('the map tab says to click a marker for its details', () => {
  render(<PanelFoot />);

  expect(screen.getByText('legend.hint')).toBeTruthy();
});

test('on a touch screen it says to tap one', () => {
  useFinger();
  render(<PanelFoot />);

  expect(screen.getByText('legend.hintTouch')).toBeTruthy();
});

test("the quests tab's foot keeps the quests' map switches, the spoiler one gone to the legend's Spoilers", () => {
  quests.value = [{ steps: [{ goal: [{ x: 0, y: 0, z: 0 }] }] }] as unknown as Quest[];
  render(<PanelFoot />);

  expect([!!screen.queryByLabelText('quests.targets'), !!screen.queryByLabelText('quests.secrets')]).toEqual([true, false]);
});
