import { afterEach, beforeEach, expect, spyOn, test } from 'bun:test';
import { fireEvent, render, screen, waitFor } from '@testing-library/preact';
import { asked, fakeApi } from '../../test/fake-api.ts';
import { games } from '../games.ts';
import { page } from '../page.ts';
import { GameLine } from './GameLine.tsx';

let reloads: ReturnType<typeof spyOn>;
beforeEach(() => {
  reloads = spyOn(page, 'reload').mockImplementation(() => {});
  games.value = [
    { id: 'a', name: 'First Game', set_up: true, shown: true },
    { id: 'b', name: 'Second Game', set_up: false, shown: false },
  ];
});

afterEach(() => reloads.mockRestore());

test('under the title: the game shown, and a button naming the other', () => {
  render(<GameLine canSwitch />);

  expect(document.querySelector('#game-name')?.textContent).toBe('First Game');
  expect(screen.getByRole('button').textContent).toContain('Second Game');
});

test('the button shows the other game: the page reloads with it', async () => {
  fakeApi({ '/api/games/show': [200, { ok: true }] });
  render(<GameLine canSwitch />);

  fireEvent.click(screen.getByRole('button'));

  await waitFor(() => expect(reloads).toHaveBeenCalled());
  expect(asked[0].body).toEqual({ id: 'b' });
});

test('on another device the game is named, with no button: switching is for this PC', () => {
  render(<GameLine canSwitch={false} />);

  expect(document.querySelector('#game-name')?.textContent).toBe('First Game');
  expect(screen.queryByRole('button')).toBeNull();
});

test('nothing is shown before the app has said which games there are', () => {
  games.value = [];

  const { container } = render(<GameLine canSwitch />);

  expect(container.textContent).toBe('');
});
