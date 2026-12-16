import { afterEach, describe, expect, test } from 'bun:test';
import { fillOf, inkOf, loadMine, mine, mineEdit, mineName, newMine, saveMine } from './mine.ts';
import { toastText } from './state.ts';
import { fakeApi as answer } from '../test/fake-api.ts';

const MK = { id: 'm1', x: 1, y: null, z: 2, color: 'blue', icon: 'ore', title: 'Ore', note: '' };
afterEach(() => {
  mine.value = [];
});

describe('a marker', () => {
  test('is new as a red star with nothing written', () => {
    expect(newMine(5, 6)).toMatchObject({ x: 5, y: null, z: 6, color: 'red', icon: 'star', title: '' });
    expect(newMine(0, 0).id).not.toBe(newMine(0, 0).id);
  });

  test('has a name, even untitled, and its colours', () => {
    expect(mineName(MK)).toBe('Ore');
    expect(mineName({ ...MK, title: '' })).toBe('mine.untitled');
    expect([fillOf('blue'), fillOf('unknown'), inkOf('white'), inkOf('blue')]).toEqual(['#4f9be0', '#e05a4f', '#1b1b1b', '#fff']);
  });
});

describe('the list', () => {
  test("is the app's after saving", async () => {
    answer({ '/api/markers': [200, { ok: true, markers: [MK] }] });

    await saveMine([MK]);

    expect(mine.value).toEqual([MK]);
  });

  test('stays as it was when saving fails, and says so', async () => {
    answer({ '/api/markers': [500, { error: 'disk full' }] });

    await saveMine([MK]);

    expect(mine.value).toEqual([]);
    expect(toastText.value).toBe('mine.saveFailed');
  });

  test("is loaded from the app, empty when it can't be", async () => {
    answer({ '/api/markers': [200, { markers: [MK] }] });
    await loadMine();
    expect(mine.value).toEqual([MK]);

    answer({});
    await loadMine();
    expect(mine.value).toEqual([]);
    expect(mineEdit.value).toBe(true);
  });
});
