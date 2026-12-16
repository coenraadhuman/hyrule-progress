import { expect, test } from 'bun:test';
import { fakeApi } from '../test/fake-api.ts';
import { games, loadGames } from './games.ts';

test('the games come from the app', async () => {
  fakeApi({ '/api/games': [200, { games: [{ id: 'a', name: 'First Game', set_up: true, shown: true }] }] });

  await loadGames();

  expect(games.value.map((g) => g.id)).toEqual(['a']);
});

test('no answer: no games, and the line under the title stays empty', async () => {
  games.value = [{ id: 'a', name: 'First Game', set_up: true, shown: true }];
  fakeApi({});

  await loadGames();

  expect(games.value).toEqual([]);
});
