import { beforeEach, describe, expect, test } from 'bun:test';
import { chooseGame, gameChip, gameInfo, gameMsg, gameStarting, live, liveOn, liveReason, loadGame, playerPos, playGame, setLive, showLive, watchLive } from './live.ts';
import { GAME } from './game.ts';
import { progress, toastText } from './state.ts';
import { asked, fakeApi as answer } from '../test/fake-api.ts';

beforeEach(() => {
  setLive(null);
  liveOn.value = true;
  gameInfo.value = null;
  gameStarting.value = false;
  progress.value = null;
});

test('the live position is where Link is live, else where the game saved', () => {
  progress.value = { slot: 1, mtime: 1, playtime: 1, done: {}, player: { x: 1, y: 2, z: 3 } };
  expect(playerPos.value).toEqual({ x: 1, y: 2, z: 3 });

  showLive({ live: true, x: 4, y: 5, z: 6, heading: 90 });
  expect(playerPos.value).toEqual({ x: 4, y: 5, z: 6, heading: 90 });
  expect(document.body.classList.contains('game-live')).toBe(true);
});

test('a port with no teleport follows Link live without the Teleport buttons', () => {
  GAME.teleport = false;
  showLive({ live: true, x: 4, y: 5, z: 6 });
  GAME.teleport = true;

  expect(live.value).toEqual({ x: 4, y: 5, z: 6, heading: undefined });
  expect(document.body.classList.contains('game-live')).toBe(false);
});

test("the live position doesn't change for the same spot again, and says why there is none", () => {
  showLive({ live: true, x: 1, y: 1, z: 1 });
  const first = live.value;
  showLive({ live: true, x: 1, y: 1, z: 1 });
  expect(live.value).toBe(first);

  showLive({ live: false, reason: 'not_in_world' });
  expect([live.value, liveReason.value]).toEqual([null, 'not_in_world']);
});

test('the live position is left alone while switched off, and gone when switched off', () => {
  const stop = watchLive();
  liveOn.value = false;
  showLive({ live: true, x: 1, y: 1, z: 1 });

  expect([live.value, liveReason.value]).toEqual([null, 'off']);
  stop();
});

describe('the Play chip', () => {
  test('says Play, Starting, Load a save or Live', () => {
    expect(gameChip.value).toBe('play');
    gameStarting.value = true;
    expect(gameChip.value).toBe('starting');
    setLive(null, 'not_in_world');
    expect(gameChip.value).toBe('open');
    setLive({ x: 0, y: 0, z: 0 });
    expect([gameChip.value, gameStarting.value]).toEqual(['live', false]);
  });
});

test('Play starts the game it knows, and switches live on', async () => {
  answer({ '/api/game': [200, { exe: 'known' }], '/api/game/start': [200, { exe: 'known' }] });
  liveOn.value = false;

  await playGame();

  expect(asked.map((a) => a.url)).toEqual(['/api/game', '/api/game/start']);
  expect([gameStarting.value, liveOn.value, toastText.value]).toEqual([true, true, 'game.starting']);
});

test('Play asks for the game first when it is not known, and stops when none is picked', async () => {
  answer({ '/api/game': [200, {}], '/api/game/choose': [500, { error: 'cancelled' }] });

  await playGame();

  expect(asked.map((a) => a.url)).toEqual(['/api/game', '/api/game/choose']);
  expect([gameStarting.value, gameMsg.value]).toEqual([false, 'cancelled']);
});

test('Play says why the game did not start', async () => {
  answer({ '/api/game/choose': [200, { exe: 'picked' }], '/api/game/start': [500, { error: 'no such file' }] });

  expect(await chooseGame()).toBe(true);
  await playGame();

  expect([gameStarting.value, toastText.value]).toEqual([false, 'no such file']);
});

test('Play knows no game when the app has none', async () => {
  answer({});
  await loadGame();
  expect(gameInfo.value).toBeNull();
});
