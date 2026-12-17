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
  render(<GameLine remote={false} />);

  expect(document.querySelector('#game-name')?.textContent).toBe('First Game');
  expect(screen.getByRole('button').textContent).toContain('Second Game');
});

test('the button shows the other game: the page reloads with it', async () => {
  fakeApi({ '/api/games/show': [200, { ok: true }] });
  render(<GameLine remote={false} />);

  fireEvent.click(screen.getByRole('button'));

  await waitFor(() => expect(reloads).toHaveBeenCalled());
  expect(asked[0].body).toEqual({ id: 'b' });
});

test('on another device the button shows the other game there only: no request, a cookie and a reload', async () => {
  games.value = games.value.map((g) => ({ ...g, set_up: true }));
  fakeApi({});
  render(<GameLine remote />);

  fireEvent.click(screen.getByRole('button'));

  await waitFor(() => expect(reloads).toHaveBeenCalled());
  expect(asked).toEqual([]);
  expect(document.cookie).toContain('hyrule_game=b');
});

test('on another device a game that is not set up has no button: setting it up is for this PC', () => {
  render(<GameLine remote />);

  expect(document.querySelector('#game-name')?.textContent).toBe('First Game');
  expect(screen.queryByRole('button')).toBeNull();
});

test('nothing is shown before the app has said which games there are', () => {
  games.value = [];

  const { container } = render(<GameLine remote={false} />);

  expect(container.textContent).toBe('');
});
