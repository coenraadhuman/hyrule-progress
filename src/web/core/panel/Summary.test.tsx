import { beforeEach, expect, test } from 'bun:test';
import { render, screen } from '@testing-library/preact';
import { data, progress } from '../state.ts';
import { Summary } from './Summary.tsx';

beforeEach(() => {
  data.value = null;
  progress.value = null;
});

test('shows the play time as a dash before a save is read, and the totals the game names', () => {
  render(<Summary />);

  expect(screen.getByText('sum.playtime').previousElementSibling?.textContent).toBe('–');
  expect(screen.getByText('sum.gems').previousElementSibling?.textContent).toBe('0 / 10');
});

test("counts what the save has done of what the map data has", () => {
  data.value = { gems: [{}, {}, {}] };
  progress.value = { slot: 1, mtime: 1, playtime: 125 * 60, done: { gem: [1, 0, 1] } };

  render(<Summary />);

  expect(screen.getByText('sum.gems').previousElementSibling?.textContent).toBe('2 / 3');
  expect(screen.getByText('sum.playtime').previousElementSibling?.textContent).toBe('time.hm');
});
