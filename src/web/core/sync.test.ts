import { beforeEach, expect, test } from 'bun:test';
import { progress, slot, status } from './state.ts';
import { applyProgress, applySlots, slots } from './sync.ts';
import type { Progress } from './types.ts';

const P: Progress = { slot: 2, mtime: 100, playtime: 60, done: {} };
beforeEach(() => {
  progress.value = null;
  slot.value = 'latest';
});

test('a chosen save whose slot is gone, or unreadable, goes back to the latest', () => {
  slot.value = '3';
  applySlots({ latest: 1, slots: [{ slot: 1, playtime: 1, mtime: 1 }, { slot: 3, playtime: 1, mtime: 1, error: 'bad' }] });

  expect(slot.value).toBe('latest');
  expect(slots.value.latest).toBe(1);
});

test('a chosen save that is still there stays chosen', () => {
  slot.value = '1';
  applySlots({ latest: 1, slots: [{ slot: 1, playtime: 1, mtime: 1 }] });

  expect(slot.value).toBe('1');
});

test('progress sent again unchanged (on reconnecting) is not drawn again', () => {
  applyProgress(P);
  const first = progress.value;

  applyProgress({ ...P });
  expect(progress.value).toBe(first);
  applyProgress({ ...P, mtime: 101 });
  expect(progress.value?.mtime).toBe(101);
  expect(status.value).toEqual({ text: 'status.live', cls: 'live' });
});
