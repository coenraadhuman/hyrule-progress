import { beforeEach, expect, test } from 'bun:test';
import { setLive } from './live.ts';
import { progress, target, toastText } from './state.ts';
import { targetView, watchArrival } from './target.ts';

beforeEach(() => {
  setLive(null);
  progress.value = { slot: 1, mtime: 1, playtime: 1, done: {}, player: { x: 0, y: 0, z: 0 } };
  target.value = null;
});

test('there is nothing to show without a target', () => {
  expect(targetView.value).toBeNull();
});

test('points on the map from where the game saved, with how far and how much higher', () => {
  target.value = { x: 1000, y: 40, z: 0, name: 'Peak' };

  expect(targetView.value).toMatchObject({ name: 'Peak', dist: '1.0 km', dy: '▲ 40 m', turn: 90, live: false });
});

test('turns with the camera while live, and leaves out a small height difference', () => {
  setLive({ x: 0, y: 0, z: 0, heading: 90 });
  target.value = { x: 0, y: null, z: -100 };

  expect(targetView.value).toMatchObject({ name: 'target.spot', dist: '100 m', dy: '', turn: -90, live: true });
});

test('has no way to show before Link is anywhere', () => {
  progress.value = null;
  target.value = { x: 1, y: 1, z: 1, name: 'A' };

  expect(targetView.value).toMatchObject({ dist: '', turn: null });
});

test('is gone when reached while live, with a note', () => {
  const stop = watchArrival();
  target.value = { x: 5, y: null, z: 5, name: 'Here' };
  expect(target.value).not.toBeNull();

  setLive({ x: 0, y: 0, z: 0 });

  expect(target.value).toBeNull();
  expect(toastText.value).toBe('target.arrived');
  stop();
});
