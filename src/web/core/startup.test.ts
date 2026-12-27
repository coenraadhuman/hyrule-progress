import { afterEach, beforeEach, expect, test } from 'bun:test';
import { mine } from './mine.ts';
import { applyData, askData } from './startup.ts';
import { data, outfits, outfitStamp, progress, quests, slot } from './state.ts';
import { asked, fakeApi } from '../test/fake-api.ts';

const SAVE = { slot: 2, mtime: 5, playtime: 1, done: {} };
const ROUTES = {
  '/data/map_data.json': [200, { shrines: [] }],
  '/data/quests.json': [200, { quests: [{ id: 'q1' }] }],
  '/data/outfits.json': [200, { sets: [{ id: 's1' }], built: 7 }],
  '/api/markers': [200, { markers: [{ id: 'm1' }] }],
  '/api/slots': [200, { latest: 2, slots: [{ slot: 2, playtime: 1, mtime: 5 }] }],
  '/api/progress?slot=latest': [200, SAVE],
} as const;

function empty(): void {
  [data.value, quests.value, outfits.value, outfitStamp.value, mine.value, progress.value] = [null, null, null, 0, [], null];
  slot.value = 'latest';
}
beforeEach(empty);
afterEach(empty);

test("all the map needs is asked for at once, before the map has started, the shown slot's progress too", () => {
  fakeApi({ ...ROUTES } as never);

  askData();

  const urls = asked.map((a) => a.url).sort();
  const data = ['/data/map_data.json', '/data/outfits.json', '/data/quests.json'];
  expect(urls).toEqual(['/api/markers', '/api/progress?slot=latest', '/api/slots', ...data]);
});

test('once the map has started, its places, lists, markers and the progress of the shown slot are in', async () => {
  fakeApi({ ...ROUTES } as never);

  await applyData(askData());

  const lists = [quests.value, outfits.value, outfitStamp.value] as unknown[];
  expect([data.value, lists]).toEqual([{ shrines: [] } as never, [[{ id: 'q1' }], [{ id: 's1' }], 7]]);
  expect([mine.value, progress.value] as unknown[]).toEqual([[{ id: 'm1' }], SAVE]);
});

test("lists the app can't give are left out, and the rest still comes in", async () => {
  const { '/data/quests.json': _, '/data/outfits.json': __, ...rest } = ROUTES;
  fakeApi({ ...rest } as never);

  await applyData(askData());

  expect([quests.value, outfits.value, outfitStamp.value, progress.value]).toEqual([null, null, 0, SAVE]);
});

test("a map the app can't give stops the start with its error", async () => {
  const { '/data/map_data.json': _, ...rest } = ROUTES;
  fakeApi({ ...rest, '/data/map_data.json': [500, { error: 'map gone' }] } as never);

  await expect(applyData(askData())).rejects.toThrow('map gone');
});

test('a slot whose save has gone shows the latest save instead', async () => {
  slot.value = '3';
  fakeApi({ ...ROUTES, '/api/progress?slot=3': [200, { ...SAVE, slot: 3 }] } as never);

  await applyData(askData());

  expect([slot.value, progress.value]).toEqual(['latest', SAVE]);
});
